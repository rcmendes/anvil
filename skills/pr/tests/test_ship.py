#!/usr/bin/env python3
"""Unit tests for scripts/ship.py.

Run directly:
    python3 -m unittest tests.test_ship -v

stdlib only. Builds real git repos in a temp dir; `gh` and `glab` are faked on PATH.
"""
import importlib.util
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

TESTS_DIR = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(TESTS_DIR, "..", "scripts", "ship.py")

spec = importlib.util.spec_from_file_location("ship_under_test", SCRIPT)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


def run_script(*args, stdin=None, env=None):
    proc = subprocess.run(["python3", "-I", SCRIPT, *args], capture_output=True, text=True,
                          input=stdin, env=env)
    return proc.returncode, proc.stdout, proc.stderr


def run_script_json(*args, **kwargs):
    code, out, err = run_script(*args, **kwargs)
    return code, json.loads(out), err


class RemoteParseTest(unittest.TestCase):
    """Pure URL parsing: the shapes `git remote get-url origin` actually prints."""

    def test_ssh_scp_like(self):
        r = mod.parse_remote("git@github.com:Acme/api-srvc.git")
        self.assertEqual((r["host"], r["org"], r["repo"], r["slug"]),
                         ("github", "Acme", "api-srvc", "Acme/api-srvc"))

    def test_https_with_and_without_dotgit(self):
        for url in ("https://github.com/Acme/api-srvc.git", "https://github.com/Acme/api-srvc"):
            r = mod.parse_remote(url)
            self.assertEqual((r["host"], r["slug"]), ("github", "Acme/api-srvc"), url)

    def test_ssh_scheme_and_trailing_slash(self):
        r = mod.parse_remote("ssh://git@github.com/Acme/api-srvc.git/")
        self.assertEqual((r["host"], r["slug"]), ("github", "Acme/api-srvc"))

    def test_self_hosted_gitlab_subgroup(self):
        r = mod.parse_remote("git@gitlab.example.com:grp/sub/api.git")
        self.assertEqual((r["host"], r["org"], r["repo"], r["slug"]),
                         ("gitlab", "grp/sub", "api", "grp/sub/api"))

    def test_other_host(self):
        r = mod.parse_remote("git@bitbucket.org:x/y.git")
        self.assertEqual(r["host"], "other")
        self.assertEqual(r["slug"], "x/y")

    def test_hostname_containing_but_not_starting_github_is_other(self):
        self.assertEqual(mod.parse_remote("git@notgithub.example.com:x/y.git")["host"], "other")
        self.assertEqual(mod.parse_remote("git@mygitlab.example.com:x/y.git")["host"], "other")

    def test_enterprise_hostnames_classify_by_prefix(self):
        self.assertEqual(mod.parse_remote("git@github.acme.com:x/y.git")["host"], "github")
        self.assertEqual(mod.parse_remote("git@gitlab.acme.com:x/y.git")["host"], "gitlab")

    def test_file_remote_is_other_without_slug(self):
        r = mod.parse_remote("file:///tmp/some/repo")
        self.assertEqual(r["host"], "other")
        self.assertIsNone(r["slug"])

    def test_unparseable_returns_none(self):
        self.assertIsNone(mod.parse_remote("not-a-remote"))
        self.assertIsNone(mod.parse_remote(""))
        self.assertIsNone(mod.parse_remote("https://github.com/onlyorg"))


class RepoFixture(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name).resolve()
        self.bindir = self.root / "bin"

    def make_repo(self, name="repo", url="git@github.com:Acme/repo.git"):
        path = self.root / name
        path.mkdir()
        env = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t",
               "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}
        subprocess.run(["git", "init", "-q"], cwd=path, check=True, env=env)
        subprocess.run(["git", "remote", "add", "origin", url], cwd=path, check=True, env=env)
        return path

    def fake_cli(self, name, script_body):
        self.bindir.mkdir(exist_ok=True)
        cli = self.bindir / name
        cli.write_text("#!/bin/sh\n" + script_body)
        cli.chmod(0o755)
        return {**os.environ, "PATH": f"{self.bindir}{os.pathsep}{os.environ['PATH']}"}


class RemoteCommandTest(RepoFixture):
    def test_remote_subcommand_reports_slug_and_host(self):
        repo = self.make_repo(url="git@gitlab.com:grp/sub/api.git")
        code, out, _ = run_script_json("remote", str(repo))
        self.assertEqual(code, 0)
        self.assertEqual((out["host"], out["slug"]), ("gitlab", "grp/sub/api"))

    def test_remote_subcommand_no_origin_errors(self):
        repo = self.root / "bare-repo"
        repo.mkdir()
        subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
        code, out, _ = run_script_json("remote", str(repo))
        self.assertEqual(code, 1)
        self.assertIn("error", out)


class PrsCommandTest(RepoFixture):
    def test_open_pr_is_reused_state(self):
        repo = self.make_repo()
        env = self.fake_cli("gh", 'echo \'[{"number":7,"url":"https://github.com/Acme/repo/pull/7","state":"OPEN"}]\'')
        code, out, _ = run_script_json("prs", str(repo), "feat/x", env=env)
        self.assertEqual(code, 0)
        self.assertEqual(out["state"], "open")
        self.assertEqual(out["open"][0]["url"], "https://github.com/Acme/repo/pull/7")
        self.assertEqual(out["tool"], "gh")

    def test_empty_list_is_none(self):
        repo = self.make_repo()
        env = self.fake_cli("gh", "echo '[]'")
        code, out, _ = run_script_json("prs", str(repo), "feat/x", env=env)
        self.assertEqual(out["state"], "none")

    def test_merged_or_closed_only_is_closed(self):
        repo = self.make_repo()
        env = self.fake_cli("gh", 'echo \'[{"number":3,"url":"u","state":"MERGED"},{"number":4,"url":"v","state":"CLOSED"}]\'')
        code, out, _ = run_script_json("prs", str(repo), "feat/x", env=env)
        self.assertEqual(out["state"], "closed")
        self.assertEqual(len(out["closed"]), 2)

    def test_failed_lookup_is_unknown_not_none(self):
        repo = self.make_repo()
        env = self.fake_cli("gh", 'echo "gh: auth required" >&2\nexit 1\n')
        code, out, _ = run_script_json("prs", str(repo), "feat/x", env=env)
        self.assertEqual(out["state"], "unknown")
        self.assertIn("auth required", out["error"])

    def test_unparseable_lookup_is_unknown(self):
        repo = self.make_repo()
        env = self.fake_cli("gh", "echo 'not json'")
        code, out, _ = run_script_json("prs", str(repo), "feat/x", env=env)
        self.assertEqual(out["state"], "unknown")

    def test_gitlab_opened_mr_is_open(self):
        repo = self.make_repo(url="git@gitlab.com:grp/api.git")
        env = self.fake_cli("glab", 'echo \'[{"iid":5,"web_url":"https://gitlab.com/grp/api/-/merge_requests/5","state":"opened"}]\'')
        code, out, _ = run_script_json("prs", str(repo), "feat/x", env=env)
        self.assertEqual(out["state"], "open")
        self.assertEqual(out["tool"], "glab")

    def test_gitlab_merged_only_is_closed(self):
        repo = self.make_repo(url="git@gitlab.com:grp/api.git")
        env = self.fake_cli("glab", 'echo \'[{"iid":5,"web_url":"u","state":"merged"}]\'')
        code, out, _ = run_script_json("prs", str(repo), "feat/x", env=env)
        self.assertEqual(out["state"], "closed")

    def test_selfhosted_gitlab_sets_gitlab_host(self):
        repo = self.make_repo(url="git@gitlab.acme.com:grp/api.git")
        env = self.fake_cli("glab", '[ "$GITLAB_HOST" = "gitlab.acme.com" ] || exit 1\n'
                            'echo \'[{"iid":1,"web_url":"u","state":"opened"}]\'')
        code, out, _ = run_script_json("prs", str(repo), "feat/x", env=env)
        self.assertEqual(out["state"], "open")
        self.assertEqual(out["host"], "gitlab")

    def test_unrecognized_state_is_unknown_not_closed(self):
        repo = self.make_repo()
        env = self.fake_cli("gh", 'echo \'[{"number":9,"url":"u","state":"LOCKED"}]\'')
        code, out, _ = run_script_json("prs", str(repo), "feat/x", env=env)
        self.assertEqual(out["state"], "unknown")
        self.assertIn("error", out)

    def test_other_host_is_unsupported_without_cli(self):
        repo = self.make_repo(url="git@bitbucket.org:x/y.git")
        code, out, _ = run_script_json("prs", str(repo), "feat/x")
        self.assertEqual(out["state"], "unsupported")
        self.assertIsNone(out["tool"])


class OrderCommandTest(unittest.TestCase):
    def order(self, payload):
        return run_script_json("order", stdin=json.dumps(payload))

    def test_linear_edges_order_blockers_first(self):
        code, out, _ = self.order({"repos": ["web", "api", "lib"],
                                   "edges": [{"repo": "web", "after": "api", "type": "merge"},
                                             {"repo": "api", "after": "lib", "type": "snapshot"}]})
        self.assertEqual(code, 0)
        self.assertEqual(out["order"], ["lib", "api", "web"])
        self.assertEqual(out["cycle"], [])

    def test_ties_keep_input_order(self):
        code, out, _ = self.order({"repos": ["c", "a", "b"], "edges": []})
        self.assertEqual(code, 0)
        self.assertEqual(out["order"], ["c", "a", "b"])

    def test_cycle_exits_1_and_names_members(self):
        code, out, _ = self.order({"repos": ["a", "b", "c"],
                                   "edges": [{"repo": "a", "after": "b", "type": "merge"}, {"repo": "b", "after": "a", "type": "merge"}]})
        self.assertEqual(code, 1)
        self.assertEqual(sorted(out["cycle"]), ["a", "b"])
        self.assertEqual(out["order"], ["c"])

    def test_self_edge_is_a_cycle(self):
        code, out, _ = self.order({"repos": ["a"], "edges": [{"repo": "a", "after": "a", "type": "merge"}]})
        self.assertEqual(code, 1)
        self.assertEqual(out["cycle"], ["a"])

    def test_edge_to_unknown_repo_is_bad_input(self):
        code, out, _ = self.order({"repos": ["a"], "edges": [{"repo": "a", "after": "ghost", "type": "merge"}]})
        self.assertEqual(code, 2)
        self.assertIn("error", out)

    def test_groups_share_the_latest_member_position(self):
        code, out, _ = self.order({"repos": ["lib", "a", "b", "web"],
                                   "edges": [{"repo": "a", "after": "lib", "type": "merge"},
                                             {"repo": "b", "after": "a", "type": "merge"}],
                                   "groups": [["a", "b"]]})
        self.assertEqual(code, 0)
        self.assertEqual(out["positions"]["a"], out["positions"]["b"])
        self.assertLess(out["positions"]["lib"], out["positions"]["a"])
        self.assertLess(out["positions"]["b"], out["positions"]["web"])

    def test_duplicate_edges_are_ignored(self):
        code, out, _ = self.order({"repos": ["a", "b"],
                                   "edges": [{"repo": "b", "after": "a", "type": "merge"}, {"repo": "b", "after": "a", "type": "merge"}]})
        self.assertEqual(code, 0)
        self.assertEqual(out["order"], ["a", "b"])

    def test_bad_json_is_input_error(self):
        code, _, _ = run_script("order", stdin="not json")
        self.assertEqual(code, 2)

    def test_malformed_groups_is_input_error(self):
        code, out, _ = self.order({"repos": ["a"], "edges": [], "groups": ["a"]})
        self.assertEqual(code, 2)
        self.assertIn("error", out)

    def test_missing_edge_type_is_input_error(self):
        code, out, _ = self.order({"repos": ["a", "b"], "edges": [{"repo": "b", "after": "a"}]})
        self.assertEqual(code, 2)
        self.assertIn("error", out)

    def test_group_contradicting_an_edge_is_input_error(self):
        code, out, _ = self.order({"repos": ["lib", "api", "web"],
                                   "edges": [{"repo": "api", "after": "lib", "type": "merge"},
                                             {"repo": "web", "after": "api", "type": "merge"}],
                                   "groups": [["lib", "web"]]})
        self.assertEqual(code, 2)
        self.assertIn("contradicts", out["error"])


if __name__ == "__main__":
    unittest.main()
