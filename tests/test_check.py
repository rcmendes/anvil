"""The helper validates the machine config without touching it."""
import hashlib
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "skills" / "config" / "scripts"))
import resolve  # noqa: E402

RULE = "### {id} T\n**Rule**: R.\n**Why**: W.\n**Severity**: judgement\n\n"
GUIDE = "# G\n\n## Use\n\nA.\n\n## Avoid\n\nB.\n"


def put(path: Path, front: str, body: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text((f"---\n{front}\n---\n\n" if front is not None else "") + body)
    return path


class Check(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(__import__("shutil").rmtree, self.tmp)
        self.shipped, self.lib = self.tmp / "shipped", self.tmp / "lib"
        put(self.shipped / "languages/kotlin.md", "name: kotlin\napplies-to: [kotlin]",
            RULE.format(id="KT-01") + RULE.format(id="KT-02"))
        put(self.lib / "languages/elixir.md", "name: elixir\napplies-to: [elixir]\nextensions: [ex]",
            RULE.format(id="EX-01"))
        put(self.lib / "guidelines/style.md", "name: style\napplies-to: any", GUIDE)

    def check(self, library="default"):
        return resolve.check(self.shipped, self.lib if library == "default" else library)

    def problems(self):
        return self.check()[0]

    def test_sound_library_is_clean(self):
        self.assertEqual(self.check(), ([], []))

    def test_missing_library_is_a_note(self):
        problems, notes = self.check(library=self.tmp / "none")
        self.assertEqual(problems, [])
        self.assertEqual(len(notes), 1)
        self.assertEqual(self.check(library=None)[0], [])

    def test_missing_front_matter(self):
        p = put(self.lib / "languages/go.md", None, RULE.format(id="GO-01"))
        self.assertEqual(self.problems(), [(p, 1, "missing front matter")])

    def test_applies_to_neither_any_nor_list(self):
        p = put(self.lib / "languages/go.md", "name: go\napplies-to: go", RULE.format(id="GO-01"))
        self.assertEqual(self.problems(), [(p, 3, "applies-to must be `any` or a list, got `go`")])

    def test_applies_to_missing(self):
        p = put(self.lib / "languages/go.md", "name: go", RULE.format(id="GO-01"))
        self.assertEqual(self.problems(), [(p, 1, "applies-to must be `any` or a list, got nothing")])

    def test_duplicate_id(self):
        p = put(self.lib / "languages/go.md", "name: go\napplies-to: [go]",
                RULE.format(id="EX-01") + RULE.format(id="GO-01"))
        self.assertEqual(self.problems(), [(p, 6, "duplicate rule id EX-01")])

    def test_override_of_shipped_id_is_not_a_duplicate(self):
        put(self.lib / "languages/kotlin.md", "name: kotlin\napplies-to: [kotlin]", RULE.format(id="KT-01"))
        self.assertEqual(self.problems(), [])

    def test_missing_required_section(self):
        p = put(self.lib / "guidelines/style.md", "name: style\napplies-to: any", "# G\n\n## Use\n\nA.\n")
        q = put(self.lib / "languages/go.md", "name: go\napplies-to: [go]",
                "### GO-01 T\n**Rule**: R.\n**Severity**: hard\n")
        self.assertEqual(sorted(self.problems()), sorted([
            (p, None, "missing section `## Avoid`"), (q, 6, "rule GO-01 lacks **Why**")]))

    def test_off_rule_needs_no_rule_line(self):
        put(self.lib / "languages/kotlin.md", "name: kotlin\napplies-to: [kotlin]",
            "### KT-02 T\n**Why**: Team.\n**Severity**: off\n")
        self.assertEqual(self.problems(), [])

    def test_entry_name_escapes_folder(self):
        p = put(self.lib / "languages/go.md", "name: ../../evil\napplies-to: [go]", RULE.format(id="GO-01"))
        self.assertEqual(self.problems(), [(p, 2, "entry name `../../evil` escapes the folder")])

    def test_symlink_escapes_folder(self):
        outside = put(self.tmp / "outside.md", "name: x\napplies-to: any", GUIDE)
        link = self.lib / "guidelines/link.md"
        os.symlink(outside, link)
        self.assertEqual(self.problems(), [(link, None, "resolves outside the folder")])

    def test_override_target_gone_from_preset(self):
        p = put(self.lib / "languages/kotlin.md", "name: kotlin\napplies-to: [kotlin]",
                "### KT-09 T\n**Why**: Team.\n**Severity**: off\n" + RULE.format(id="KT-10"))
        self.assertEqual(self.problems(), [(p, 6, "KT-09 is switched off but is not in the shipped preset")])

    def test_check_changes_nothing(self):
        put(self.lib / "languages/go.md", None, "x")
        snap = lambda: {str(f): hashlib.md5(f.read_bytes()).hexdigest() for f in self.tmp.rglob("*") if f.is_file()}
        before = snap()
        self.check()
        self.assertEqual(before, snap())

    def test_cli_exit_code_and_home(self):
        import contextlib, io
        home = self.tmp / "home"
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = resolve.main(["--check", "--shipped", str(self.shipped), "--library", str(self.lib)])
        self.assertEqual(code, 0)
        put(self.lib / "languages/go.md", None, "x")
        with contextlib.redirect_stdout(out):
            code = resolve.main(["--check", "--shipped", str(self.shipped), "--library", str(self.lib)])
        self.assertEqual(code, 1)
        self.assertIn("go.md:1: missing front matter", out.getvalue())


if __name__ == "__main__":
    unittest.main()
