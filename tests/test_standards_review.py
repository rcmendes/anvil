"""standards-review builds its rules with the resolver; it runs with no machine config."""
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL = (ROOT / "skills" / "standards-review" / "SKILL.md").read_text()
RESOLVE = ROOT / "skills" / "config" / "scripts" / "resolve.py"


def ids(path: Path):
    return [l.split()[1] for l in path.read_text().splitlines() if l.startswith("### ")]


class Skill(unittest.TestCase):
    """The review's steps name the resolver, as `standards-review` is the prose that drives it."""

    def test_calls_resolver_per_language_into_scratch(self):
        self.assertIn("../config/scripts/resolve.py", SKILL)
        self.assertIn(".scratch/standards/", SKILL)
        self.assertRegex(SKILL, r"--language <language>")

    def test_guidelines_never_reviewed(self):
        self.assertRegex(SKILL, r"(?i)never pass `--guideline`")
        self.assertIn("guidelines", SKILL.lower())

    def test_missing_entry_is_a_note_and_never_stops_the_review(self):
        self.assertRegex(SKILL, r"`missing`")
        self.assertRegex(SKILL, r"(?i)still complete the review")

    def test_no_machine_config_is_not_an_error(self):
        self.assertRegex(SKILL, r"(?i)no machine config")

    def test_does_not_merge_by_hand(self):
        self.assertNotIn("combine them by id", SKILL)


class Resolved(unittest.TestCase):
    """What the skill's resolver call returns, against a throwaway home (never the real one)."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(__import__("shutil").rmtree, self.tmp)
        self.home = self.tmp / "home"
        self.home.mkdir()

    def run_(self, *args, library=True):
        self.n = getattr(self, "n", 0) + 1
        out = self.tmp / f"out{self.n}.md"
        env = {**os.environ, "BEDROCK_HOME": str(self.home)}
        r = subprocess.run([sys.executable, str(RESOLVE), "--out", str(out), *args],
                           env=env, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        return out, json.loads(r.stdout)

    def lib(self, rel, front, body):
        p = self.home / "library" / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(f"---\n{front}\n---\n\n# T\n\n{body}")

    def test_no_machine_config_uses_shipped_presets(self):
        out, rep = self.run_("--language", "kotlin")
        self.assertIn("KT-01", ids(out))
        self.assertEqual(rep["missing"], [])

    def test_library_override_applies_and_off_is_dropped(self):
        self.lib("languages/kotlin.md", "name: kotlin\napplies-to: [kotlin]",
                 "### KT-01 T\n**Rule**: Mine.\n**Why**: Because.\n**Severity**: judgement\n\n"
                 "### KT-02 T\n**Why**: Team choice.\n**Severity**: off\n")
        out, _ = self.run_("--language", "kotlin")
        self.assertIn("**Rule**: Mine.", out.read_text())
        self.assertNotIn("KT-02", ids(out))

    def test_named_entry_missing_gives_note_and_output(self):
        out, rep = self.run_("--language", "kotlin", "--design", "hexagonal", "--design", "nope")
        self.assertEqual(rep["missing"], ["design/nope"])
        self.assertIn("Not on this machine", out.read_text())
        self.assertIn("HEX-01", ids(out))

    def test_design_for_one_language_is_not_checked_on_another(self):
        self.lib("design/kt-only.md", "name: kt-only\napplies-to: [kotlin]",
                 "### ME-01 T\n**Rule**: R.\n**Why**: W.\n**Severity**: judgement\n")
        kt, _ = self.run_("--language", "kotlin", "--design", "kt-only")
        go, _ = self.run_("--language", "go", "--design", "kt-only")
        self.assertIn("ME-01", ids(kt))
        self.assertNotIn("ME-01", ids(go))

    def test_guidelines_not_passed_gives_no_rules(self):
        self.lib("guidelines/kotlin-backend.md", "name: kotlin-backend\napplies-to: [kotlin]",
                 "Use sealed classes.\n")
        out, _ = self.run_("--language", "kotlin")
        self.assertNotIn("sealed", out.read_text())
