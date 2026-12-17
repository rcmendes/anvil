"""Install steps name only Anvil (ISSUES-12): Pocock's skills are vendored, not installed separately."""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def install_section():
    text = (ROOT / "README.md").read_text()
    match = re.search(r"(?ms)^## Install\n(.*?)(?=^## )", text)
    assert match, "README has no Install section"
    return match.group(1)


class InstallDocs(unittest.TestCase):
    def test_install_sections_name_no_pocock_plugin_or_installer(self):
        section = install_section()
        for harness in ("### Claude Code", "### Codex", "### Devin"):
            self.assertIn(harness, section)
        self.assertNotRegex(section, r"(?i)pocock")
        self.assertNotIn("mattpocock", section)
        self.assertNotIn("skills@latest", section)

    def test_readme_does_not_say_anvil_sits_beside_pocock_plugin(self):
        text = (ROOT / "README.md").read_text()
        self.assertNotIn("sits beside", text)
        self.assertNotIn("does not replace Pocock's plugin", text)

    def test_harnesses_does_not_say_anvil_leaves_pocock_skills_unvendored(self):
        text = (ROOT / "skills" / "harnesses.md").read_text()
        self.assertNotRegex(text, r"(?i)does not (patch or )?vendor")


if __name__ == "__main__":
    unittest.main()
