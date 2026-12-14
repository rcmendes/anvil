"""Structural checks for every skill: frontmatter is valid and bundled files it names exist."""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILLS = sorted(p.parent for p in (ROOT / "skills").glob("*/SKILL.md"))
# Backticked paths inside a skill dir, e.g. `scripts/ship.py`, `format.md`, `trackers/orbit.md`.
REF = re.compile(r"`((?:[\w-]+/)*[\w.-]+\.(?:md|py|html))`")


def frontmatter(skill: Path) -> dict:
    m = re.match(r"---\n(.*?)\n---\n", (skill / "SKILL.md").read_text(), re.S)
    assert m, f"{skill.name}: missing frontmatter"
    out = {}
    for line in m.group(1).splitlines():
        k, _, v = line.partition(":")
        out[k.strip()] = v.strip().strip('"')
    return out


class SkillStructure(unittest.TestCase):
    def test_user_only_lists_name_every_user_only_skill(self):
        user_only = {s.name for s in SKILLS if frontmatter(s).get("disable-model-invocation") == "true"}
        for doc in ("CODING_STANDARDS.md", "CONTRIBUTING.md"):
            line = next(l for l in (ROOT / doc).read_text().splitlines() if "`setup-project`" in l and "`ask`" in l)
            listed = set(re.findall(r"`([\w-]+)`", line.split("(", 1)[1].split(")", 1)[0]))
            self.assertEqual(listed, user_only, doc)

    def test_skills_found(self):
        self.assertGreaterEqual(len(SKILLS), 10)

    def test_frontmatter(self):
        for s in SKILLS:
            with self.subTest(skill=s.name):
                fm = frontmatter(s)
                self.assertEqual(fm.get("name"), s.name)
                self.assertGreater(len(fm.get("description", "")), 40)

    def test_bundled_references_exist(self):
        for s in SKILLS:
            text = (s / "SKILL.md").read_text()
            for ref in set(REF.findall(text)):
                head = ref.split("/")[0]
                # only check paths that look bundled with this skill
                if (s / head).exists():
                    with self.subTest(skill=s.name, ref=ref):
                        self.assertTrue((s / ref).exists())

    def test_plugin_manifest(self):
        import json
        plugin = json.loads((ROOT / ".claude-plugin/plugin.json").read_text())
        self.assertEqual(plugin["name"], "anvil")
        self.assertRegex(plugin["version"], r"^\d+\.\d+\.\d+$")


CAPABILITY_MAP = ROOT / "skills" / "harnesses.md"


class CapabilityMap(unittest.TestCase):
    """skills/harnesses.md is a plain file beside the skill folders, linked once by every skill."""

    def test_map_exists_and_is_not_a_skill(self):
        self.assertTrue(CAPABILITY_MAP.is_file())
        # a skill is a directory holding SKILL.md; the map is a bare file at the skills root
        self.assertFalse((CAPABILITY_MAP.parent / CAPABILITY_MAP.stem).is_dir())

    def test_every_skill_links_the_map_exactly_once(self):
        for s in SKILLS:
            text = (s / "SKILL.md").read_text()
            with self.subTest(skill=s.name):
                self.assertEqual(text.count("harnesses.md"), 1)
                self.assertIn("](../harnesses.md)", text)

    def test_map_covers_every_fallback(self):
        text = CAPABILITY_MAP.read_text()
        low = text.lower()
        for needle in ("skill tool", "multiple-choice", "sub-agent", "refus", "pocock", "degraded"):
            with self.subTest(needle=needle):
                self.assertIn(needle, low)
        # the skill-call fallback resolves a namespaced name and stops on an ambiguous bare name
        self.assertIn("namespaced", low)
        self.assertIn("ambiguous", low)
        # numbered text-block questions carry a recommendation
        self.assertIn("numbered text blocks", low)
        self.assertIn("recommendation", low)
        # spec mode without parallel sub-agents dispatches one Implementer at a time
        self.assertIn("one at a time", low)
        # the refusal rule: inferring a script's output is a forbidden workaround
        self.assertIn("workaround", low)

    def test_implement_and_implementer_carry_the_refusal_rule(self):
        for name in ("implement", "implementer"):
            text = (ROOT / "skills" / name / "SKILL.md").read_text()
            with self.subTest(skill=name):
                self.assertIn("refused action ends the step as a blocker", text)
                self.assertIn("workaround", text)
                self.assertIn("real run", text)


if __name__ == "__main__":
    unittest.main()
