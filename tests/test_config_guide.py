"""The config guide (docs/config.md) and its example Library stay true (ISSUES-94)."""
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "skills" / "config" / "scripts"))
import machine  # noqa: E402
import resolve  # noqa: E402

GUIDE = ROOT / "docs" / "config.md"
EXAMPLES = ROOT / "docs" / "examples" / "library"
SECTIONS = ["Machine config and project config", "First steps and the folder tree", "config.yaml keys",
            "Entry types", "Recipes", "How a project uses entries", "Who consumes entries, and what is not checked",
            "Sharing and portability", "Health checks with doctor"]


class ExampleLibrary(unittest.TestCase):
    def test_examples_validate_with_the_helper(self):
        problems, _ = resolve.check(ROOT / "skills" / "config" / "library", EXAMPLES)
        self.assertEqual(problems, [])

    def test_check_fails_when_an_example_breaks(self):
        with tempfile.TemporaryDirectory() as t:
            lib = Path(t) / "library"
            shutil.copytree(EXAMPLES, lib)
            f = next((lib / "languages").glob("*.md"))
            f.write_text(f.read_text().replace("applies-to:", "applies:", 1))
            problems, _ = resolve.check(ROOT / "skills" / "config" / "library", lib)
            self.assertTrue(problems)

    def test_every_entry_kind_has_an_example(self):
        for folder in resolve.FOLDERS:
            self.assertTrue(list((EXAMPLES / folder).glob("*.md")), folder)
        kinds = {resolve.split(p.read_text())[0].get("kind") for p in (EXAMPLES / "design").glob("*.md")}
        self.assertEqual(kinds, {"style", "pattern"})


class Guide(unittest.TestCase):
    text = GUIDE.read_text() if GUIDE.exists() else ""

    def test_nine_sections_in_adr_order(self):
        heads = re.findall(r"^## (?:\d+\. )?(.*)$", self.text, re.M)
        self.assertEqual(heads, SECTIONS)

    def test_commands_use_the_current_names(self):
        self.assertIn("/bedrock:setup-project", self.text)
        self.assertIn("/bedrock:config", self.text)
        # built in two pieces so this file itself does not trip the old-skill-name scan in test_flow_contracts
        self.assertNotRegex(self.text, "/bedrock:" + "setup" + r"\b(?!-)")

    def test_readme_and_generated_readme_point_to_the_guide(self):
        self.assertIn("docs/config.md", (ROOT / "README.md").read_text())
        self.assertIn("docs/config.md", machine.README)
        self.assertLessEqual(len(machine.README.splitlines()), 10)

    def test_every_example_file_is_named_in_the_guide(self):
        for p in EXAMPLES.rglob("*.md"):
            self.assertIn(str(p.relative_to(ROOT)), self.text)


if __name__ == "__main__":
    unittest.main()
