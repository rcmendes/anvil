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


def loop_section():
    match = re.search(r"(?m)^## The autonomous loop\n((?:(?!## )[^\n]*\n)*)", (ROOT / "README.md").read_text())
    assert match, "README has no 'The autonomous loop' section"
    return match.group(1)


class LoopDocs(unittest.TestCase):
    def test_readme_names_the_gate_the_settings_with_defaults_and_the_escalation_events(self):
        section = loop_section()
        self.assertIn("skills/implement/scripts/gate.py", section)
        for setting, default in (("max_attempts", "3"), ("verify_timeout_minutes", "30"),
                                 ("reviewer", "claude:opus"), ("driver", "native")):
            self.assertRegex(section, rf"`{setting}`[^\n]*\b{default}\b")
        self.assertIn("prose", section)
        self.assertRegex(section, r"(?i)three escalation events")
        for event in ("outside the approved spec", "gate stop", "cannot run"):
            self.assertIn(event, section)
        self.assertRegex(section, r"(?i)time limit[^\n]*`blocked`[^\n]*not a fourth")
        self.assertRegex(section, r"(?i)tamper")
        self.assertRegex(section, r"`driver`[^\n]*Stop hook[^\n]*whatever it says")
        self.assertRegex(section, r"`/steward`[^\n]*`/anvil:pr`|`/anvil:pr`[^\n]*`/steward`")

    def test_readme_no_longer_says_anvil_has_no_gate(self):
        self.assertNotRegex((ROOT / "README.md").read_text(), r"no gate|0 state files")

    def test_harnesses_lists_hook_workflow_and_agents_with_a_fallback_per_harness(self):
        text = (ROOT / "skills" / "harnesses.md").read_text()
        for piece in ("Stop hook", "workflows/implement-loop.js", "agents/"):
            row = re.search(rf"(?m)^\|[^\n]*{re.escape(piece)}[^\n]*\|[^\n]*\|[^\n]*\|[^\n]*\|\s*$", text)
            self.assertTrue(row, f"no feature-map row for {piece}")
        self.assertEqual(len(re.findall(r"(?m)^- \*\*Loop driver\*\*", text)), 1)
        self.assertNotRegex(text, r"(?m)^\|[^\n]*(Stop hook|implement-loop\.js|`agents/`)[^\n]*\| Not (registered|read|used)")

    def test_config_guide_points_at_the_loop_settings(self):
        self.assertRegex((ROOT / "docs" / "config.md").read_text(), r"max_attempts[^\n]*setup-project")


if __name__ == "__main__":
    unittest.main()
