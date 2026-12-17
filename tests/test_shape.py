"""The vendored wayfinder skill is Anvil's `shape` (ISSUES-14): renamed, adapted, Anvil-owned."""
import re
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ALLOWED = {
    "skills.lock.json",  # the Upstream path
    "README.md",  # the upstream map
    "skills/shape/SKILL.md",  # the credit line naming the Upstream skill
}


class Shape(unittest.TestCase):
    def test_folder_is_renamed(self):
        self.assertTrue((ROOT / "skills" / "shape" / "SKILL.md").is_file())
        self.assertFalse((ROOT / "skills" / "wayfinder").exists())
        self.assertRegex((ROOT / "skills/shape/SKILL.md").read_text(), r"(?m)^name: shape$")

    def test_skill_names_the_anvil_setup_skill(self):
        text = (ROOT / "skills/shape/SKILL.md").read_text()
        self.assertIn("/anvil:setup-project", text)
        self.assertNotIn("setup-matt-pocock-skills", text)

    def test_the_tracker_heading_is_kept(self):
        self.assertIn("## Wayfinding operations", (ROOT / "skills/setup-project/trackers/orbit.md").read_text())
        self.assertIn("Wayfinding operations", (ROOT / "skills/shape/SKILL.md").read_text())

    def test_word_wayfinder_only_where_it_names_upstream(self):
        files = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split()
        for f in files:
            path = ROOT / f
            if not path.is_file() or f in ALLOWED or f.startswith("tests/"):
                continue
            with self.subTest(file=f):
                self.assertNotRegex(path.read_text(errors="ignore").lower(), r"wayfinder")

    def test_no_anvil_file_names_the_slash_command(self):
        files = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split()
        for f in files:
            if f in ALLOWED or f.startswith("tests/") or not (ROOT / f).is_file():
                continue
            with self.subTest(file=f):
                self.assertIsNone(re.search(r"/(anvil:)?wayfinder\b", (ROOT / f).read_text(errors="ignore")))


if __name__ == "__main__":
    unittest.main()
