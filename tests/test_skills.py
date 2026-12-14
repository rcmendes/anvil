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

    def test_user_only_flags_match_across_harnesses(self):
        # ADR 0007: a user-only skill carries every harness's user-only flag at once —
        # Claude's disable-model-invocation, Devin's triggers: [user], and a Codex
        # agents/openai.yaml sidecar that turns implicit invocation off.
        for s in SKILLS:
            fm = frontmatter(s)
            user_only = fm.get("disable-model-invocation") == "true"
            sidecar = s / "agents" / "openai.yaml"
            triggers = fm.get("triggers", "")
            with self.subTest(skill=s.name):
                if user_only:
                    self.assertIn("user", triggers)
                    self.assertNotIn("model", triggers)
                    self.assertTrue(sidecar.exists(), f"{s.name}: missing agents/openai.yaml")
                    self.assertIn("allow_implicit_invocation: false",
                                  sidecar.read_text())
                else:
                    self.assertNotIn("disable-model-invocation", fm,
                                     f"{s.name}: model-invocable skill has Claude's flag")
                    self.assertNotIn("triggers", fm, f"{s.name}: model-invocable skill has triggers")
                    self.assertFalse(sidecar.exists(),
                                     f"{s.name}: model-invocable skill has agents/openai.yaml")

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


if __name__ == "__main__":
    unittest.main()
