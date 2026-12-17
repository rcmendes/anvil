"""The maintainer script's `own` command and update's merge of Anvil-owned skills (ADR 0008).

Every test reads a local stand-in upstream; nothing touches the network.
"""
import contextlib
import io
import json
import shutil
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_vendor_update import UpdateFixture, git, snapshot, write  # noqa: E402
import lockfile  # noqa: E402
import vendor_skills  # noqa: E402

BASE_TEXT = "line 1\nline 2\nline 3\nline 4\nline 5\n"


class MergeFixture(UpdateFixture):
    """The update fixture plus `delta`, an Anvil-owned skill recorded at D1; upstream then moves to D2."""

    def setUp(self):
        super().setUp()
        up_delta = self.up / "skills" / "engineering" / "delta"
        write(up_delta / "SKILL.md", BASE_TEXT)
        write(up_delta / "old.md", "going away\n")
        write(up_delta / "kept.md", "kept\n")
        git(self.up, "add", "-A")
        git(self.up, "commit", "-q", "-m", "D1")
        self.d1 = self.rev()
        dst = self.project / "skills" / "delta"
        shutil.copytree(up_delta, dst)
        lock = self.lock()
        lock["skills"]["delta"] = {
            "owner": "anvil", "upstream_path": "skills/engineering/delta",
            "commit": self.d1, "hash": lockfile.hash_folder(dst)}
        write(self.project / lockfile.LOCK_NAME, json.dumps(lock, indent=2) + "\n")
        git(self.project, "add", "-A")
        git(self.project, "commit", "-q", "-m", "delta")
        # Upstream edits line 5, adds a file and removes one.
        write(up_delta / "SKILL.md", BASE_TEXT.replace("line 5", "line 5 upstream"))
        write(up_delta / "new.md", "brand new\n")
        (up_delta / "old.md").unlink()
        git(self.up, "add", "-A")
        git(self.up, "commit", "-q", "-m", "D2")
        self.d2 = self.rev()
        self.delta = self.project / "skills" / "delta"

    def own(self, name):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = vendor_skills.main(["own", name, "--project", str(self.project)])
        return code, out.getvalue(), err.getvalue()


class Own(UpdateFixture):
    def test_marking_a_skill_sets_its_owner_and_changes_nothing_else(self):
        before = self.lock()
        code, _, _ = MergeFixture.own(self, "gamma")
        self.assertEqual(code, 0)
        expected = json.loads(json.dumps(before))
        expected["skills"]["gamma"]["owner"] = "anvil"
        self.assertEqual(self.lock(), expected)

    def test_an_unknown_skill_stops_and_changes_nothing(self):
        before = snapshot(self.project)
        code, _, err = MergeFixture.own(self, "nope")
        self.assertNotEqual(code, 0)
        self.assertIn("nope", err)
        self.assertEqual(snapshot(self.project), before)


class Merge(MergeFixture):
    def test_a_local_edit_and_a_separate_upstream_change_are_both_kept_and_the_commit_advances(self):
        write(self.delta / "SKILL.md", BASE_TEXT.replace("line 1", "line 1 local"))
        code, out, _ = self.run_update(self.up)
        self.assertEqual(code, 0)
        self.assertEqual((self.delta / "SKILL.md").read_text(),
                         BASE_TEXT.replace("line 1", "line 1 local").replace("line 5", "line 5 upstream"))
        self.assertIn("merged skills/delta/SKILL.md", out.splitlines())
        entry = self.lock()["skills"]["delta"]
        self.assertEqual(entry["commit"], self.rev())
        self.assertEqual(entry["owner"], "anvil")
        self.assertEqual(entry["hash"], lockfile.hash_folder(self.delta))

    def test_a_conflicting_change_leaves_markers_naming_the_file_and_the_commit_stays(self):
        write(self.delta / "SKILL.md", BASE_TEXT.replace("line 5", "line 5 local"))
        code, out, _ = self.run_update(self.up)
        self.assertEqual(code, 0)
        text = (self.delta / "SKILL.md").read_text()
        self.assertIn("<<<<<<< skills/delta/SKILL.md", text)
        self.assertIn(">>>>>>> skills/delta/SKILL.md", text)
        self.assertIn("line 5 local", text)
        self.assertIn("line 5 upstream", text)
        self.assertIn("conflict skills/delta/SKILL.md", out.splitlines())
        self.assertEqual(self.lock()["skills"]["delta"]["commit"], self.d1)

    def test_a_rerun_over_unresolved_markers_does_not_nest_them(self):
        write(self.delta / "SKILL.md", BASE_TEXT.replace("line 5", "line 5 local"))
        self.run_update(self.up)
        first = (self.delta / "SKILL.md").read_text()
        _, out, _ = self.run_update(self.up)
        self.assertEqual((self.delta / "SKILL.md").read_text(), first)
        self.assertIn("conflict skills/delta/SKILL.md", out.splitlines())
        self.assertEqual(self.lock()["skills"]["delta"]["commit"], self.d1)

    def test_a_resolved_conflict_advances_the_commit_and_keeps_the_resolution_untouched(self):
        write(self.delta / "SKILL.md", BASE_TEXT.replace("line 5", "line 5 local"))
        self.run_update(self.up)
        resolved = BASE_TEXT.replace("line 5", "line 5 local")
        write(self.delta / "SKILL.md", resolved)
        code, out, _ = self.run_update(self.up)
        self.assertEqual(code, 0)
        self.assertEqual((self.delta / "SKILL.md").read_text(), resolved)
        self.assertNotIn("conflict skills/delta/SKILL.md", out.splitlines())
        entry = self.lock()["skills"]["delta"]
        self.assertEqual(entry["commit"], self.d2)
        self.assertEqual(entry["hash"], lockfile.hash_folder(self.delta))
        self.assertNotIn("pending", entry)
        after = snapshot(self.project)
        self.run_update(self.up)
        self.assertEqual(snapshot(self.project), after)

    def test_files_added_and_removed_upstream_are_applied_and_listed(self):
        code, out, _ = self.run_update(self.up)
        self.assertEqual(code, 0)
        self.assertEqual((self.delta / "new.md").read_text(), "brand new\n")
        self.assertFalse((self.delta / "old.md").exists())
        self.assertTrue((self.delta / "kept.md").exists())
        lines = out.splitlines()
        self.assertIn("added skills/delta/new.md", lines)
        self.assertIn("removed skills/delta/old.md", lines)

    def test_a_file_edited_here_and_removed_upstream_is_a_conflict_and_is_kept(self):
        write(self.delta / "old.md", "edited here\n")
        _, out, _ = self.run_update(self.up)
        self.assertEqual((self.delta / "old.md").read_text(), "edited here\n")
        self.assertIn("conflict skills/delta/old.md", out.splitlines())
        self.assertEqual(self.lock()["skills"]["delta"]["commit"], self.d1)

    def assert_unresolved_conflict_is_stable(self, path):
        """Two updates with no maintainer action: the second changes nothing and the commit never moves."""
        self.run_update(self.up)
        after_first = snapshot(self.project)
        self.assertEqual(self.lock()["skills"]["delta"]["commit"], self.d1)
        code, out, _ = self.run_update(self.up)
        self.assertEqual(code, 0)
        self.assertEqual(snapshot(self.project), after_first)
        self.assertEqual(self.lock()["skills"]["delta"]["commit"], self.d1)
        self.assertIn(f"conflict {path}", out.splitlines())

    def test_a_marker_less_conflict_edited_here_removed_upstream_is_not_resolved_by_a_rerun(self):
        write(self.delta / "old.md", "edited here\n")
        self.assert_unresolved_conflict_is_stable("skills/delta/old.md")

    def test_a_marker_less_conflict_deleted_here_changed_upstream_is_not_resolved_by_a_rerun(self):
        (self.delta / "SKILL.md").unlink()
        self.assert_unresolved_conflict_is_stable("skills/delta/SKILL.md")

    def test_a_marker_less_conflict_git_cannot_merge_is_not_resolved_by_a_rerun(self):
        write(self.delta / "SKILL.md", BASE_TEXT.replace("line 1", "line 1 local"))
        with mock.patch.object(vendor_skills, "three_way", return_value=None):
            self.assert_unresolved_conflict_is_stable("skills/delta/SKILL.md")

    def test_a_marker_less_conflict_counts_as_resolved_once_the_maintainer_changes_the_file(self):
        write(self.delta / "old.md", "edited here\n")
        self.run_update(self.up)
        write(self.delta / "old.md", "decided\n")
        self.run_update(self.up)
        self.assertEqual((self.delta / "old.md").read_text(), "decided\n")
        entry = self.lock()["skills"]["delta"]
        self.assertEqual(entry["commit"], self.d2)
        self.assertNotIn("pending", entry)

    def test_a_marker_less_conflict_counts_as_resolved_once_the_maintainer_deletes_the_file(self):
        write(self.delta / "old.md", "edited here\n")
        self.run_update(self.up)
        (self.delta / "old.md").unlink()
        self.run_update(self.up)
        self.assertFalse((self.delta / "old.md").exists())
        self.assertEqual(self.lock()["skills"]["delta"]["commit"], self.d2)

    def test_a_skill_untouched_locally_takes_upstream_exactly(self):
        self.run_update(self.up)
        self.assertEqual(snapshot(self.delta), snapshot(self.up / "skills" / "engineering" / "delta"))
        self.assertEqual(self.lock()["skills"]["delta"]["commit"], self.d2)

    def test_a_second_run_in_a_row_changes_nothing(self):
        write(self.delta / "SKILL.md", BASE_TEXT.replace("line 1", "line 1 local"))
        self.run_update(self.up)
        after_first = snapshot(self.project)
        code, out, _ = self.run_update(self.up)
        self.assertEqual(code, 0)
        self.assertEqual(snapshot(self.project), after_first)
        self.assertNotIn("merged", out)

    def test_a_recorded_commit_the_clone_lacks_stops_and_changes_nothing(self):
        lock = self.lock()
        lock["skills"]["delta"]["commit"] = "f" * 40
        write(self.project / lockfile.LOCK_NAME, json.dumps(lock, indent=2) + "\n")
        before = snapshot(self.project)
        code, _, err = self.run_update(self.up)
        self.assertNotEqual(code, 0)
        self.assertIn("delta", err)
        self.assertEqual(snapshot(self.project), before)

    def test_the_merge_makes_no_commit(self):
        write(self.delta / "SKILL.md", BASE_TEXT.replace("line 1", "line 1 local"))
        self.run_update(self.up)
        head = vendor_skills.git(self.project, "rev-parse", "HEAD").stdout.strip()
        self.assertNotEqual(head, self.d2)
        self.assertEqual(vendor_skills.git(self.project, "log", "--oneline").stdout.count("\n"), 2)


if __name__ == "__main__":
    unittest.main()
