"""The lock file records every vendored skill at the upstream baseline commit (ADR 0008)."""
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "skills" / "doctor" / "scripts"))
import lockfile  # noqa: E402

BASELINE = "0cf239c83ccd814b53e8d526dd7bef0e9a49aca3"
VENDORED = {
    "code-review", "codebase-design", "diagnosing-bugs", "domain-modeling", "grilling", "handoff",
    "improve-codebase-architecture", "pr", "prototype", "research", "tdd", "teach",
    "to-questionnaire", "triage", "wait-what", "wayfinder", "writing-for-agents",
}
ANVIL_OWNED = {"code-review", "triage"}  # edited only for the setup-command text


class SetupText(unittest.TestCase):
    def test_vendored_skills_name_anvils_setup_not_pocock_s(self):
        for name in sorted(ANVIL_OWNED):
            with self.subTest(skill=name):
                text = (ROOT / "skills" / name / "SKILL.md").read_text()
                self.assertNotIn("/setup-matt-pocock-skills", text)
                self.assertIn("/anvil:setup-project", text)


class LockEntries(unittest.TestCase):
    def setUp(self):
        self.lock = lockfile.load(ROOT / lockfile.LOCK_NAME)

    def test_the_seventeen_vendored_folders_have_an_entry(self):
        self.assertEqual(set(self.lock["skills"]), VENDORED)

    def test_each_entry_has_the_expected_owner_at_the_baseline_commit(self):
        for name, entry in self.lock["skills"].items():
            with self.subTest(skill=name):
                self.assertEqual(entry["owner"], "anvil" if name in ANVIL_OWNED else "upstream")
                self.assertEqual(entry["commit"], BASELINE)
                self.assertTrue(entry["upstream_path"].endswith("/" + name))
                self.assertRegex(entry["hash"], r"^[0-9a-f]{64}$")

    def test_recorded_hash_matches_the_folder(self):
        for name, entry in self.lock["skills"].items():
            with self.subTest(skill=name):
                self.assertEqual(lockfile.hash_folder(ROOT / "skills" / name), entry["hash"])


class HashFolder(unittest.TestCase):
    def make(self, text: bytes, newline: bytes):
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, ignore_errors=True)
        (tmp / "sub").mkdir()
        (tmp / "SKILL.md").write_bytes(text.replace(b"\n", newline))
        (tmp / "sub" / "a.md").write_bytes(b"one\ntwo\n".replace(b"\n", newline))
        return tmp

    def test_same_hash_for_lf_and_crlf(self):
        lf = lockfile.hash_folder(self.make(b"alpha\nbeta\n", b"\n"))
        crlf = lockfile.hash_folder(self.make(b"alpha\nbeta\n", b"\r\n"))
        self.assertEqual(lf, crlf)

    def test_a_changed_byte_changes_the_hash(self):
        before = self.make(b"alpha\nbeta\n", b"\n")
        h = lockfile.hash_folder(before)
        (before / "sub" / "a.md").write_bytes(b"one\ntwx\n")
        self.assertNotEqual(lockfile.hash_folder(before), h)

    def test_a_renamed_file_changes_the_hash(self):
        d = self.make(b"alpha\n", b"\n")
        h = lockfile.hash_folder(d)
        (d / "sub" / "a.md").rename(d / "sub" / "b.md")
        self.assertNotEqual(lockfile.hash_folder(d), h)

    def test_the_lock_file_is_json_at_the_repo_root(self):
        json.loads((ROOT / lockfile.LOCK_NAME).read_text())


if __name__ == "__main__":
    unittest.main()
