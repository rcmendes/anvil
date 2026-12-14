"""`/bedrock:config` creates the machine config safely: idempotent, contained, validated after every write.

The machine tests point BEDROCK_HOME and HOME at temporary folders, so none can touch the real machine config.
"""
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL = ROOT / "skills" / "config" / "SKILL.md"
SCRIPT = ROOT / "skills" / "config" / "scripts" / "machine.py"


def snapshot(folder: Path):
    return {str(p.relative_to(folder)): (p.read_bytes() if p.is_file() else None) for p in sorted(folder.rglob("*"))}


class MachineConfig(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(__import__("shutil").rmtree, self.tmp)
        self.home, self.root = self.tmp / "home", self.tmp / "elsewhere" / "bedrock"
        self.home.mkdir()

    def run_machine(self, *args, root="default"):
        env = {**os.environ, "HOME": str(self.home), "BEDROCK_HOME": str(self.root if root == "default" else root)}
        if root is None:
            del env["BEDROCK_HOME"]
        return subprocess.run([sys.executable, "-B", str(SCRIPT), *args], capture_output=True, text=True, env=env)

    def config(self):
        return (self.root / "config.yaml").read_text()

    def test_first_run_creates_the_tree_and_readme(self):
        r = self.run_machine()
        self.assertEqual(r.returncode, 0, r.stderr)
        for d in ("languages", "design", "guidelines"):
            self.assertTrue((self.root / "library" / d).is_dir(), d)
        self.assertLess(len((self.root / "README.md").read_text().splitlines()), 20)
        self.assertIn("isolation: worktree", self.config())

    def test_second_run_changes_nothing(self):
        self.run_machine()
        before = snapshot(self.root)
        r = self.run_machine()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(snapshot(self.root), before)

    def test_existing_entries_are_never_overwritten_or_removed(self):
        self.run_machine()
        mine = self.root / "library" / "guidelines" / "mine.md"
        mine.write_text("mine")
        (self.root / "README.md").write_text("edited by the user")
        self.run_machine()
        self.assertEqual(mine.read_text(), "mine")
        self.assertEqual((self.root / "README.md").read_text(), "edited by the user")

    def test_nothing_outside_bedrock_home_is_touched(self):
        self.run_machine("--isolation", "branch")
        self.assertEqual(list(self.home.iterdir()), [])
        self.assertEqual([p.name for p in self.root.parent.iterdir()], ["bedrock"])

    def test_default_root_is_dot_bedrock_in_home(self):
        r = self.run_machine(root=None)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue((self.home / ".bedrock" / "config.yaml").is_file())

    def test_isolation_default_is_recorded(self):
        self.run_machine()
        self.assertEqual(self.run_machine("--isolation", "branch").returncode, 0)
        self.assertIn("isolation: branch", self.config())

    def test_unknown_isolation_is_rejected_and_writes_nothing(self):
        self.run_machine()
        before = snapshot(self.root)
        r = self.run_machine("--isolation", "teleport")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("teleport", r.stderr)
        self.assertEqual(snapshot(self.root), before)
        self.assertFalse(self.run_machine("--isolation", "current", root=self.tmp / "fresh").returncode == 0)
        self.assertFalse((self.tmp / "fresh").exists())

    def test_language_choices_are_recorded_and_replaced_per_language(self):
        self.run_machine("--language", "kotlin", "--design", "hexagonal,ddd", "--guideline", "kotlin-backend")
        self.run_machine("--language", "typescript", "--design", "ddd")
        self.run_machine("--language", "kotlin", "--design", "ddd", "--guideline", "kotlin-backend,logging")
        text = self.config()
        self.assertEqual(text.count("  kotlin:"), 1)
        self.assertIn("  kotlin:\n    design: [ddd]\n    guidelines: [kotlin-backend, logging]\n", text)
        self.assertIn("  typescript:\n    design: [ddd]\n    guidelines: []\n", text)
        self.assertIn("isolation: worktree", text)

    def test_hand_edited_config_is_never_rewritten(self):
        self.run_machine()
        (self.root / "config.yaml").write_text("isolation: branch\n# my note\nlanguages: {}\n")
        before = snapshot(self.root)
        self.assertEqual(self.run_machine().returncode, 0)
        self.assertNotEqual(self.run_machine("--isolation", "worktree").returncode, 0)
        self.assertEqual(snapshot(self.root), before)

    def test_unsafe_names_are_rejected(self):
        for args in (("--language", "../x"), ("--language", "go", "--design", "a b"), ("--language", "go", "--guideline", "a:b")):
            with self.subTest(args=args):
                self.assertNotEqual(self.run_machine(*args).returncode, 0)

    def test_design_without_language_is_rejected(self):
        self.assertNotEqual(self.run_machine("--design", "ddd").returncode, 0)

    def test_validation_result_is_shown_after_every_write(self):
        first = self.run_machine()
        self.assertRegex(first.stdout, r"validation: ok")
        later = self.run_machine("--isolation", "branch")
        self.assertRegex(later.stdout, r"validation: ok")
        (self.root / "library" / "guidelines" / "bad.md").write_text("no front matter")
        r = self.run_machine("--isolation", "worktree")
        self.assertIn("validation: 1 problem", r.stdout)
        self.assertIn("bad.md", r.stdout)
        self.assertEqual(r.returncode, 0, "problems in the Library are reported, they do not undo the write")

    def test_hand_edited_isolation_is_reported_with_file_and_line(self):
        self.run_machine()
        for bad in ("teleport", "current"):
            (self.root / "config.yaml").write_text(f"languages: {{}}\nisolation: {bad}\n")
            r = self.run_machine()
            self.assertIn("validation: 1 problem", r.stdout)
            self.assertIn(f"{self.root / 'config.yaml'}:2: unknown isolation `{bad}`", r.stdout)

    def test_unchanged_run_still_shows_the_validation(self):
        self.run_machine()
        self.assertIn("validation: ok", self.run_machine().stdout)


class SkillContract(unittest.TestCase):
    text = SKILL.read_text()

    def test_user_only_and_named(self):
        head = self.text.split("\n---\n")[0]
        self.assertIn("name: config", head)
        self.assertIn("disable-model-invocation: true", head)

    def test_names_the_helper_and_the_override(self):
        for needle in ("scripts/machine.py", "BEDROCK_HOME", "~/.bedrock", "After every write, show the validation"):
            self.assertIn(needle, self.text)

    def test_never_touches_a_project(self):
        self.assertRegex(self.text, r"never (touches|writes to) a project")

    def test_evals_and_tests_use_a_temporary_folder(self):
        self.assertRegex(self.text, r"temporary folder")
        evals = (ROOT / "evals" / "run.py").read_text()
        self.assertIn("BEDROCK_HOME", evals)
        for t in (ROOT / "tests").glob("test_*.py"):
            src = t.read_text()
            self.assertFalse(re.search(r"expanduser\(['\"]~/\.bedrock|Path\.home\(\)\s*/\s*['\"]\.bedrock", src), t.name)


if __name__ == "__main__":
    unittest.main()
