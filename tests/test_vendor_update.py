"""The maintainer script's update command (ADR 0008): replace upstream-owned skills, record the new commit.

Every test reads a local stand-in upstream; nothing touches the network.
"""
import contextlib
import io
import json
import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_vendor_status import GITHUB, Fixture, git, write  # noqa: E402,F401
import lockfile  # noqa: E402
import vendor_skills  # noqa: E402

LICENSE_TEXT = "MIT License\n\nCopyright (c) stand-in\n"


def snapshot(root):
    root = Path(root)
    return {p.relative_to(root).as_posix(): p.read_bytes()
            for p in sorted(root.rglob("*")) if p.is_file() and ".git" not in p.relative_to(root).parts}


class UpdateFixture(Fixture):
    """The status fixture plus a recorded licence, a script change in beta, and a git repo around the project."""

    def setUp(self):
        super().setUp()
        beta = self.up / "skills" / "engineering" / "beta"
        write(beta / "scripts" / "run.py", "print('beta v2')\n")
        write(beta / "scripts" / "extra.py", "print('new')\n")
        write(self.up / "LICENSE", LICENSE_TEXT)
        git(self.up, "add", "-A")
        git(self.up, "commit", "-q", "-m", "v3")
        self.head = self.rev()
        lock = json.loads((self.project / lockfile.LOCK_NAME).read_text())
        write(self.project / "LICENSES" / "up.MIT", LICENSE_TEXT)
        lock["licenses"] = {"up": {
            "path": "LICENSES/up.MIT", "upstream_path": "LICENSE", "commit": self.base,
            "hash": lockfile.hash_file(self.project / "LICENSES" / "up.MIT")}}
        write(self.project / lockfile.LOCK_NAME, json.dumps(lock, indent=2) + "\n")
        git(self.project, "init", "-q")
        git(self.project, "config", "user.email", "t@example.com")
        git(self.project, "config", "user.name", "t")
        git(self.project, "add", "-A")
        git(self.project, "commit", "-q", "-m", "vendored")
        self.project_head = subprocess.run(
            ["git", "-C", str(self.project), "rev-parse", "HEAD"], check=True, capture_output=True, text=True).stdout.strip()

    def run_update(self, source=None, clone=None):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = vendor_skills.main(
                ["update", *([str(source)] if source else []), "--project", str(self.project)], clone=clone)
        return code, out.getvalue(), err.getvalue()

    def lock(self):
        return json.loads((self.project / lockfile.LOCK_NAME).read_text())


class Update(UpdateFixture):
    def test_an_upstream_owned_skill_equals_upstream_and_records_the_new_commit(self):
        code, _, _ = self.run_update(self.up)
        self.assertEqual(code, 0)
        entry = self.lock()["skills"]["beta"]
        self.assertEqual(entry["commit"], self.head)
        self.assertEqual(entry["hash"], lockfile.hash_folder(self.up / "skills" / "engineering" / "beta"))
        self.assertEqual(snapshot(self.project / "skills" / "beta"),
                         snapshot(self.up / "skills" / "engineering" / "beta"))

    def test_a_locally_edited_upstream_owned_skill_is_replaced(self):
        self.run_update(self.up)
        self.assertEqual((self.project / "skills" / "gamma" / "SKILL.md").read_text(), "gamma v1\n")

    def test_a_file_upstream_dropped_is_removed(self):
        write(self.project / "skills" / "alpha" / "stale.md", "old\n")
        self.run_update(self.up)
        self.assertFalse((self.project / "skills" / "alpha" / "stale.md").exists())

    def test_a_skill_the_project_owns_keeps_its_local_edit_when_upstream_did_not_touch_it(self):
        lock = self.lock()
        lock["skills"]["gamma"]["owner"] = "anvil"
        write(self.project / lockfile.LOCK_NAME, json.dumps(lock, indent=2) + "\n")
        self.run_update(self.up)
        self.assertEqual((self.project / "skills" / "gamma" / "SKILL.md").read_text(), "gamma edited here\n")
        self.assertEqual(self.lock()["skills"]["gamma"]["owner"], "anvil")

    def test_a_second_run_in_a_row_changes_nothing(self):
        self.run_update(self.up)
        after_first = snapshot(self.project)
        code, out, _ = self.run_update(self.up)
        self.assertEqual(code, 0)
        self.assertEqual(snapshot(self.project), after_first)
        self.assertNotIn("changed", out)

    def test_the_licence_text_is_refreshed_and_its_commit_recorded(self):
        self.run_update(self.up)
        entry = self.lock()["licenses"]["up"]
        self.assertEqual(entry["commit"], self.head)
        self.assertEqual((self.project / "LICENSES" / "up.MIT").read_text(), LICENSE_TEXT)


class LicenceChanged(UpdateFixture):
    def test_a_different_upstream_licence_stops_naming_it_and_changes_nothing(self):
        write(self.up / "LICENSE", "Something else entirely\n")
        git(self.up, "commit", "-q", "-am", "relicense")
        before = snapshot(self.project)
        code, out, err = self.run_update(self.up)
        self.assertNotEqual(code, 0)
        self.assertIn("licence up (", err)
        self.assertIn("LICENSE", err)
        self.assertEqual(out, "")
        self.assertEqual(snapshot(self.project), before)


class Report(UpdateFixture):
    def test_every_changed_file_is_listed_and_scripts_are_marked(self):
        code, out, _ = self.run_update(self.up)
        lines = out.splitlines()
        by_path = {line.split()[1]: line for line in lines if line.startswith(("changed ", "added ", "removed "))}
        self.assertIn("skills/beta/SKILL.md", by_path)
        self.assertIn("skills/beta/scripts/run.py", by_path)
        self.assertIn("skills/gamma/SKILL.md", by_path)
        self.assertIn("skills.lock.json", by_path)
        self.assertTrue(by_path["skills/beta/scripts/extra.py"].startswith("added "))
        self.assertIn("[scripts/]", by_path["skills/beta/scripts/extra.py"])
        self.assertTrue(by_path["skills/beta/scripts/run.py"].startswith("changed "))
        self.assertIn("[scripts/]", by_path["skills/beta/scripts/run.py"])
        self.assertNotIn("[scripts/]", by_path["skills/beta/SKILL.md"])
        self.assertNotIn("skills/alpha/SKILL.md", by_path)


class NoCommitNoPush(UpdateFixture):
    def test_update_makes_no_commit_and_no_push(self):
        self.run_update(self.up)
        head = subprocess.run(["git", "-C", str(self.project), "rev-parse", "HEAD"],
                              check=True, capture_output=True, text=True).stdout.strip()
        self.assertEqual(head, self.project_head)
        status = subprocess.run(["git", "-C", str(self.project), "status", "--porcelain"],
                                check=True, capture_output=True, text=True).stdout
        self.assertIn("skills/beta/SKILL.md", status)
        self.assertEqual(self.rev(), self.head)


class Source(UpdateFixture):
    def test_a_clone_with_another_origin_stops_and_changes_nothing(self):
        git(self.up, "remote", "set-url", "origin", "https://github.com/someone/skills.git")
        before = snapshot(self.project)
        code, _, err = self.run_update(self.up)
        self.assertNotEqual(code, 0)
        self.assertIn("https://github.com/someone/skills.git", err)
        self.assertEqual(snapshot(self.project), before)

    def test_no_source_argument_reads_the_github_address(self):
        asked = []

        def stand_in(url):
            asked.append(url)
            return self.up
        code, _, _ = self.run_update(clone=stand_in)
        self.assertEqual(code, 0)
        self.assertEqual(asked, [GITHUB])

    def test_a_skill_script_in_the_clone_is_not_run(self):
        self.run_update(self.up)
        self.assertFalse((self.tmp / "MARKER").exists())


if __name__ == "__main__":
    unittest.main()
