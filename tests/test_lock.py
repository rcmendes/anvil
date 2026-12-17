"""The lock file records every vendored skill at the upstream baseline commit (ADR 0008)."""
import json
import re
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
    "to-questionnaire", "triage", "wait-what", "shape", "wizard", "writing-for-agents",
}
# Anvil-owned: edited only for the setup-command text, the shape rename, and `/anvil:` skill references.
ANVIL_OWNED = {"code-review", "triage", "shape", "teach", "wizard"}
SETUP_TEXT_EDITED = {"code-review", "triage", "shape"}  # teach and wizard name no setup command
RENAMED = {"shape": "wayfinder"}  # the lock entry keeps the upstream folder name


class SetupText(unittest.TestCase):
    def test_vendored_skills_name_anvils_setup_not_pocock_s(self):
        for name in sorted(SETUP_TEXT_EDITED):
            with self.subTest(skill=name):
                text = (ROOT / "skills" / name / "SKILL.md").read_text()
                self.assertNotIn("/setup-matt-pocock-skills", text)
                self.assertIn("/anvil:setup-project", text)


class LockEntries(unittest.TestCase):
    def setUp(self):
        self.lock = lockfile.load(ROOT / lockfile.LOCK_NAME)

    def test_the_eighteen_vendored_folders_have_an_entry(self):
        self.assertEqual(set(self.lock["skills"]), VENDORED)

    def test_each_entry_has_the_expected_owner_at_the_baseline_commit(self):
        for name, entry in self.lock["skills"].items():
            with self.subTest(skill=name):
                self.assertEqual(entry["owner"], "anvil" if name in ANVIL_OWNED else "upstream")
                self.assertEqual(entry["commit"], BASELINE)
                self.assertTrue(entry["upstream_path"].endswith("/" + RENAMED.get(name, name)))
                self.assertRegex(entry["hash"], r"^[0-9a-f]{64}$")

    def test_recorded_hash_matches_the_folder(self):
        for name, entry in self.lock["skills"].items():
            with self.subTest(skill=name):
                self.assertEqual(lockfile.hash_folder(ROOT / "skills" / name), entry["hash"])


ADAPTED = ("grill", "specify", "decompose", "retro", "setup-project", "ask", "shape")


PAIRS = {
    "grill": "grill-with-docs",
    "specify": "to-spec",
    "decompose": "to-tickets",
    "retro": "retro",
    "setup-project": "setup-matt-pocock-skills",
    "ask": "ask-matt",
    "shape": "wayfinder",
}


def readme_pairs() -> dict:
    """The Anvil -> Upstream rows of the README table in the License section."""
    readme = (ROOT / "README.md").read_text()
    section = readme.split("\n## License\n", 1)[1].split("\n---", 1)[0]
    return dict(re.findall(r"^\| `([^`]+)` \| `([^`]+)` \|\s*$", section, re.MULTILINE))


class AdaptedPairs(unittest.TestCase):
    def setUp(self):
        self.lock = lockfile.load(ROOT / lockfile.LOCK_NAME)

    def test_lock_lists_exactly_the_seven_pairs(self):
        self.assertEqual(self.lock["adapted"], PAIRS)

    def test_readme_table_lists_exactly_the_seven_pairs(self):
        self.assertEqual(readme_pairs(), PAIRS)

    def test_readme_table_and_lock_agree(self):
        self.assertEqual(readme_pairs(), self.lock["adapted"])

    def test_adapted_skills_stay_out_of_the_vendored_map_so_structure_checks_cover_them(self):
        # tests/test_skills.py exempts every key of lock["skills"]; shape is already there (ISSUES-13).
        for name in sorted(set(PAIRS) - {"shape"}):
            with self.subTest(skill=name):
                self.assertNotIn(name, self.lock["skills"])

    def test_each_adapted_skill_names_its_upstream_skill(self):
        # shape is excluded: its folder is hash-locked in lock["skills"] and is not edited here.
        for name, upstream in PAIRS.items():
            if name == "shape":
                continue
            with self.subTest(skill=name):
                text = (ROOT / "skills" / name / "SKILL.md").read_text()
                self.assertIn(f"Adapted from mattpocock/skills (`{upstream}`), MIT License.", text)


class LicenceRecord(unittest.TestCase):
    def setUp(self):
        self.lock = lockfile.load(ROOT / lockfile.LOCK_NAME)
        self.entry = self.lock["licenses"]["mattpocock-skills"]

    def test_entry_names_the_file_upstream_path_and_baseline_commit(self):
        self.assertEqual(self.entry["path"], "LICENSES/mattpocock-skills.MIT")
        self.assertEqual(self.entry["upstream_path"], "LICENSE")
        self.assertEqual(self.entry["commit"], BASELINE)

    def test_recorded_hash_matches_the_file(self):
        self.assertRegex(self.entry["hash"], r"^[0-9a-f]{64}$")
        self.assertEqual(lockfile.hash_file(ROOT / self.entry["path"]), self.entry["hash"])

    def test_file_is_the_mit_text_of_matt_pocock(self):
        text = (ROOT / self.entry["path"]).read_text()
        self.assertIn("MIT License", text)
        self.assertIn("Matt Pocock", text)
        self.assertIn("Permission is hereby granted", text)

    def test_hash_file_ignores_line_endings(self):
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, ignore_errors=True)
        (tmp / "a").write_bytes(b"x\ny\n")
        (tmp / "b").write_bytes(b"x\r\ny\r\n")
        self.assertEqual(lockfile.hash_file(tmp / "a"), lockfile.hash_file(tmp / "b"))


class ReadmeLicenceSection(unittest.TestCase):
    def section(self):
        readme = (ROOT / "README.md").read_text()
        return readme.split("\n## License\n", 1)[1].split("\n---", 1)[0]

    def test_names_the_licence_file_and_upstream(self):
        text = self.section()
        self.assertIn("LICENSES/mattpocock-skills.MIT", text)
        self.assertIn("mattpocock/skills", text)

    def test_lists_every_vendored_and_adapted_skill(self):
        text = self.section()
        for name in sorted((VENDORED - {"wayfinder"}) | set(ADAPTED)):
            with self.subTest(skill=name):
                self.assertIn("`" + name + "`", text)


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
