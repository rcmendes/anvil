"""The maintainer script's status command (ADR 0008): current, behind or drifted, per vendored skill.

Every test reads a local stand-in upstream; nothing touches the network.
"""
import contextlib
import io
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "skills" / "doctor" / "scripts"))
import lockfile  # noqa: E402
import vendor_skills  # noqa: E402

GITHUB = "https://github.com/mattpocock/skills.git"


def git(cwd, *args):
    subprocess.run(["git", "-C", str(cwd), *args], check=True, capture_output=True, text=True)


def write(path, text):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


class Fixture(unittest.TestCase):
    """A stand-in upstream with three skills, and a project vendoring them at its first commit."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.up = self.tmp / "upstream"
        self.project = self.tmp / "project"
        self.up.mkdir()
        git(self.up, "init", "-q")
        git(self.up, "config", "user.email", "t@example.com")
        git(self.up, "config", "user.name", "t")
        git(self.up, "remote", "add", "origin", GITHUB)
        for name in ("alpha", "beta", "gamma"):
            write(self.up / "skills" / "engineering" / name / "SKILL.md", f"{name} v1\n")
            # A script that would leave a marker if anything ran it.
            write(self.up / "skills" / "engineering" / name / "scripts" / "run.py",
                  f"from pathlib import Path\nPath({str(self.tmp / 'MARKER')!r}).write_text('ran')\n")
        git(self.up, "add", "-A")
        git(self.up, "commit", "-q", "-m", "v1")
        self.base = self.rev()
        skills = {}
        for name in ("alpha", "beta", "gamma"):
            src = self.up / "skills" / "engineering" / name
            dst = self.project / "skills" / name
            shutil.copytree(src, dst)
            skills[name] = {
                "owner": "upstream",
                "upstream_path": f"skills/engineering/{name}",
                "commit": self.base,
                "hash": lockfile.hash_folder(dst),
            }
        write(self.project / lockfile.LOCK_NAME, json.dumps({"upstream": GITHUB, "skills": skills}))
        # beta moves on upstream; gamma is edited locally.
        write(self.up / "skills" / "engineering" / "beta" / "SKILL.md", "beta v2\n")
        git(self.up, "commit", "-q", "-am", "v2")
        write(self.project / "skills" / "gamma" / "SKILL.md", "gamma edited here\n")

    def rev(self):
        return subprocess.run(["git", "-C", str(self.up), "rev-parse", "HEAD"], check=True, capture_output=True, text=True).stdout.strip()

    def run_status(self, source=None, clone=None):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = vendor_skills.main(
                ["status", *([str(source)] if source else []), "--project", str(self.project)], clone=clone)
        return code, out.getvalue(), err.getvalue()


class Status(Fixture):
    def test_reports_a_current_a_behind_and_a_drifted_skill(self):
        code, out, _ = self.run_status(self.up)
        self.assertEqual(code, 0)
        lines = out.splitlines()
        self.assertEqual(lines, ["alpha: current", "beta: behind", "gamma: drifted"])

    def test_a_skill_both_drifted_and_behind_is_reported_drifted(self):
        write(self.up / "skills" / "engineering" / "gamma" / "SKILL.md", "gamma v2\n")
        git(self.up, "commit", "-q", "-am", "v3")
        _, out, _ = self.run_status(self.up)
        self.assertIn("gamma: drifted", out.splitlines())

    def test_a_recorded_commit_the_clone_does_not_have_is_behind(self):
        lock = json.loads((self.project / lockfile.LOCK_NAME).read_text())
        lock["skills"]["alpha"]["commit"] = "f" * 40
        write(self.project / lockfile.LOCK_NAME, json.dumps(lock))
        _, out, _ = self.run_status(self.up)
        self.assertIn("alpha: behind", out.splitlines())


class Source(Fixture):
    def test_a_clone_path_makes_no_network_call(self):
        def no_network(url):
            raise AssertionError("fetched " + url)
        code, _, _ = self.run_status(self.up, clone=no_network)
        self.assertEqual(code, 0)

    def test_no_source_argument_reads_the_github_address(self):
        asked = []

        def stand_in(url):
            asked.append(url)
            return self.up
        code, out, _ = self.run_status(clone=stand_in)
        self.assertEqual(code, 0)
        self.assertEqual(asked, [GITHUB])
        self.assertIn("beta: behind", out.splitlines())

    def test_a_clone_with_another_origin_stops_and_names_it(self):
        git(self.up, "remote", "set-url", "origin", "https://github.com/someone/skills.git")
        code, out, err = self.run_status(self.up)
        self.assertNotEqual(code, 0)
        self.assertIn("https://github.com/someone/skills.git", err)
        self.assertEqual(out, "")

    def test_a_clone_without_an_origin_stops(self):
        git(self.up, "remote", "remove", "origin")
        code, out, err = self.run_status(self.up)
        self.assertNotEqual(code, 0)
        self.assertEqual(out, "")

    def test_a_near_miss_origin_is_refused(self):
        git(self.up, "remote", "set-url", "origin", "https://github.com/mattpocock/skills")
        code, _, err = self.run_status(self.up)
        self.assertNotEqual(code, 0)
        self.assertIn("https://github.com/mattpocock/skills", err)


class NothingIsRun(Fixture):
    def test_a_skill_script_in_the_clone_is_not_run(self):
        marker = self.tmp / "MARKER"
        self.assertFalse(marker.exists())
        self.run_status(self.up)
        self.assertFalse(marker.exists())


if __name__ == "__main__":
    unittest.main()
