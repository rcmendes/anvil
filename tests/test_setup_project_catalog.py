"""setup-project offers the catalog by detected language and recommends the machine defaults (ISSUES-91).

Every run points ANVIL_HOME and HOME at temporary folders, so none can read the real machine config.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "skills" / "setup-project" / "scripts" / "catalog.py"
SKILL = ROOT / "skills" / "setup-project" / "SKILL.md"
FORMAT = ROOT / "skills" / "config" / "library" / "format.md"


def entry(folder, name, applies, **extra):
    fm = "".join(f"{k}: {v}\n" for k, v in {"name": name, "description": '"x"', "applies-to": applies, **extra}.items())
    return folder, f"{name}.md", f"---\n{fm}---\n\n# {name}\n"


class Catalog(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        self.shipped, self.home, self.anvil = self.tmp / "shipped", self.tmp / "home", self.tmp / "anvil"
        self.home.mkdir()
        for e in (entry("languages", "kotlin", "[kotlin]"), entry("languages", "go", "[go]"),
                  entry("design", "ddd", "any", kind="pattern")):
            self.put(self.shipped, *e)

    def put(self, base, folder, name, text):
        (base / folder).mkdir(parents=True, exist_ok=True)
        (base / folder / name).write_text(text)

    def run_catalog(self, *args):
        env = {**os.environ, "HOME": str(self.home), "ANVIL_HOME": str(self.anvil)}
        r = subprocess.run([sys.executable, "-B", str(SCRIPT), "--shipped", str(self.shipped), *args],
                           capture_output=True, text=True, env=env)
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout)

    def names(self, data):
        return {(e["folder"], e["name"]) for e in data["entries"]}

    def test_entry_offered_only_when_any_or_a_detected_language(self):
        lib = self.anvil / "library"
        for e in (entry("guidelines", "kotlin-backend", "[kotlin]"), entry("guidelines", "go-cli", "[go]"),
                  entry("guidelines", "tdd-notes", "any"), entry("guidelines", "no-key", "[]")):
            self.put(lib, *e)
        self.put(lib, "guidelines", "bare.md", "---\nname: bare\n---\n")  # missing applies-to is never `any`
        got = self.names(self.run_catalog("--language", "kotlin"))
        self.assertEqual(got, {("languages", "kotlin"), ("design", "ddd"),
                               ("guidelines", "kotlin-backend"), ("guidelines", "tdd-notes")})

    def test_machine_defaults_are_recommendations_for_offered_names_only(self):
        self.put(self.anvil / "library", *entry("guidelines", "kotlin-backend", "[kotlin]"))
        (self.anvil / "config.yaml").write_text(
            "isolation: branch\nlanguages:\n  kotlin:\n    design: [ddd, gone]\n    guidelines: [kotlin-backend]\n"
            "  go:\n    design: [ddd]\n    guidelines: []\n")
        d = self.run_catalog("--language", "kotlin")["defaults"]
        self.assertEqual(d["isolation"], "branch")
        self.assertEqual(d["design"], ["ddd"])  # `gone` is not in the catalog; go is not detected
        self.assertEqual(d["guidelines"], ["kotlin-backend"])

    def test_no_machine_config_means_no_defaults_and_no_library(self):
        data = self.run_catalog("--language", "kotlin")
        self.assertFalse(data["library"])
        self.assertEqual(data["defaults"], {"isolation": None, "design": [], "guidelines": []})
        self.assertFalse(self.anvil.exists())  # read-only

    def test_library_with_entries_has_no_hint(self):
        self.put(self.anvil / "library", *entry("guidelines", "tdd-notes", "any"))
        self.assertTrue(self.run_catalog("--language", "kotlin")["library"])

    def test_library_entry_of_a_shipped_name_is_listed_once(self):
        self.put(self.anvil / "library", *entry("languages", "kotlin", "[kotlin]"))
        entries = [e for e in self.run_catalog("--language", "kotlin")["entries"] if e["name"] == "kotlin"]
        self.assertEqual(len(entries), 1)


class Contract(unittest.TestCase):
    def test_skill_states_the_catalog_rules(self):
        text = SKILL.read_text()
        for phrase in (
            "scripts/catalog.py",
            "`guidelines` key",
            "names only",
            "copy no Library file",
            "/anvil:config` adds your own entries",
            "once",
            "preselect",
            "recommended",
            "show the diff",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, text)

    def test_languages_question_lists_catalog_entries_and_rerun_shows_key_diff(self):
        text = SKILL.read_text()
        self.assertIn("List the `languages` entries", text)
        self.assertIn("shows a diff of the `standards`, `design` and `guidelines` key changes before writing them", text)

    def test_consumers_know_the_guidelines_key(self):
        impl = (ROOT / "skills/implement/SKILL.md").read_text()
        self.assertIn("`--guideline` from each `guidelines` entry by name", impl)
        self.assertIn("a name not on this machine lands in `missing`", impl)
        sr = (ROOT / "skills/standards-review/SKILL.md").read_text()
        self.assertEqual(sr.count("`standards`, `design` and `guidelines`"), 3)

    def test_rerun_takes_diagnoses_from_doctor(self):
        text = SKILL.read_text()
        self.assertIn("anvil:doctor --scope project --root", text)
        rerun = text.split("### Re-running on an older project")[1]
        # the re-run no longer holds its own comparison logic for adapters or .gitignore
        self.assertNotIn("Compare the operations", rerun)
        self.assertNotIn("section the project's file lacks", rerun)
        self.assertIn("ADR 0006", rerun)

    def test_format_documents_guidelines_and_standards_scope(self):
        text = FORMAT.read_text()
        self.assertIn("guidelines: [kotlin-backend]", text)
        self.assertRegex(text, r"present `standards` key limits")
        self.assertIn("`implement`", text)

    def test_keys_stay_consistent_with_implement_and_standards_review(self):
        for f in ("implement", "standards-review"):
            self.assertRegex((ROOT / "skills" / f / "SKILL.md").read_text(), r"--standards")
        self.assertIn("path-valued `design`", SKILL.read_text())


class AgentSkillsBlock(unittest.TestCase):
    """setup-project writes the `## Agent skills` block to AGENTS.md only; CLAUDE.md gets a pointer (ISSUES-99)."""

    def setUp(self):
        self.text = SKILL.read_text()

    def test_block_lives_only_in_agents_md(self):
        self.assertIn("`AGENTS.md`", self.text)
        self.assertNotIn("block in `CLAUDE.md` if it exists", self.text)
        self.assertNotRegex(self.text, r"block in `CLAUDE\.md` if it exists")

    def test_claude_md_gets_one_pointer_line_not_a_copy(self):
        self.assertIn("one-line pointer", self.text)
        self.assertIn("never a copy of the block", self.text)
        self.assertIn("only home is `AGENTS.md`", self.text)

    def test_rerun_migrates_and_is_idempotent(self):
        self.assertIn("idempotent", self.text)
        self.assertIn("move it verbatim into `AGENTS.md`", self.text)
        self.assertIn("changes nothing", self.text)


LOOP = ROOT / "skills" / "setup-project" / "scripts" / "loop_settings.py"


class LoopSettings(unittest.TestCase):
    """setup-project asks for the loop's settings and the reviewer; an absent one uses its default (ISSUES-119)."""

    def settings(self, front, harness="claude"):
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp)
        (tmp / "docs/agents").mkdir(parents=True)
        (tmp / "docs/agents/layout.md").write_text(f"---\ntopology: single\n{front}---\n")
        r = subprocess.run([sys.executable, "-B", str(LOOP), str(tmp), "--harness", harness], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout)

    def test_no_loop_settings_use_the_defaults(self):
        d = self.settings("verify: make test\n")
        self.assertEqual((d["max_attempts"], d["verify_timeout_minutes"], d["reviewer"], d["driver"]),
                         (3, 30, "claude:opus", "native"))
        self.assertEqual(d["missing"], ["max_attempts", "verify_timeout_minutes", "reviewer", "driver"])
        self.assertEqual(self.settings("", "codex")["driver"], "prose")
        self.assertEqual(self.settings("", "codex")["reviewer"], "codex")

    def test_written_settings_win_and_a_rerun_misses_only_the_absent_ones(self):
        d = self.settings("max_attempts: 5\nverify_timeout_minutes: 0.5\nreviewer: codex\n")
        self.assertEqual((d["max_attempts"], d["verify_timeout_minutes"], d["reviewer"]), (5, 0.5, "codex"))
        self.assertEqual(d["missing"], ["driver"])

    def test_invalid_values_are_reported_not_silently_accepted(self):
        d = self.settings("max_attempts: 0\nverify_timeout_minutes: soon\nreviewer: gpt\ndriver: magic\n")
        self.assertEqual(d["invalid"], ["max_attempts", "verify_timeout_minutes", "reviewer", "driver"])
        self.assertEqual((d["max_attempts"], d["verify_timeout_minutes"], d["reviewer"], d["driver"]),
                         (3, 30, "claude:opus", "native"))

    def test_missing_layout_fails_loudly(self):
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp)
        r = subprocess.run([sys.executable, "-B", str(LOOP), str(tmp), "--harness", "claude"], capture_output=True, text=True)
        self.assertNotEqual(r.returncode, 0)

    def test_skill_asks_the_settings_and_a_rerun_asks_invalid_ones_again(self):
        text = SKILL.read_text()
        for key in ("max_attempts", "verify_timeout_minutes", "reviewer", "driver"):
            with self.subTest(key=key):
                self.assertIn(f"{key}:", text)
        self.assertIn("loop_settings.py", text)
        self.assertIn("stronger than the implementer", text)
        self.assertIn("`missing` and `invalid`", text)

    def test_gate_reads_the_cap_and_limit_from_the_layout_the_skill_shows(self):
        example = re.search(r"```md\n(---\n.*?\n---)\n```", SKILL.read_text(), re.S).group(1)
        example = example.replace("max_attempts: 3", "max_attempts: 4").replace("verify_timeout_minutes: 30", "verify_timeout_minutes: 7")
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp)
        (tmp / "docs/agents").mkdir(parents=True)
        (tmp / "docs/agents/layout.md").write_text(example + "\n")
        git = lambda *a: subprocess.run(["git", "-C", str(tmp), "-c", "user.name=t", "-c", "user.email=t@t", *a],
                                        capture_output=True, text=True, check=True)
        git("init", "-q", "-b", "main")
        git("commit", "-q", "--allow-empty", "-m", "base")
        r = subprocess.run([sys.executable, "-B", str(ROOT / "skills/implement/scripts/gate.py"), "--repo", str(tmp),
                            "--ticket", "T-1", "--base", "main", "--verify", "true", "--out", str(tmp / "out")],
                           capture_output=True, text=True)
        out = json.loads(r.stdout)
        self.assertEqual((out["max_attempts"], out["verify_timeout_minutes"]), (4, 7), r.stderr)
