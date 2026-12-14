"""The entry helper writes a drafted Library entry only after a yes, and only a valid one."""
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "skills" / "config" / "scripts"))
import entry  # noqa: E402

RULE = "### EX-01 T\n**Rule**: R.\n**Why**: W.\n**Severity**: judgement\n**Source**: {src}\n"
URL = "https://example.com/style"


class Entry(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(__import__("shutil").rmtree, self.tmp)
        self.home = self.tmp / "home"
        old = {k: os.environ.get(k) for k in ("BEDROCK_HOME", "HOME")}
        os.environ["BEDROCK_HOME"] = str(self.home)
        os.environ["HOME"] = str(self.tmp)
        self.addCleanup(lambda: [os.environ.__setitem__(k, v) if v else os.environ.pop(k, None) for k, v in old.items()])

    def draft(self, front, body, name="d.md"):
        p = self.tmp / name
        p.write_text(f"---\n{front}\n---\n\n{body}")
        return p

    def run_(self, *args):
        return entry.main([str(a) for a in args])

    def written(self, folder, name):
        return (self.home / "library" / folder / f"{name}.md").exists()

    def test_nothing_written_without_yes(self):
        d = self.draft("name: elixir\ndescription: \"d\"\napplies-to: [elixir]\nextensions: [ex]", "# E\n\n" + RULE.format(src="s"))
        self.assertEqual(self.run_("--kind", "language", d), 0)
        self.assertFalse(self.written("languages", "elixir"))
        self.assertEqual(self.run_("--kind", "language", d, "--yes"), 0)
        self.assertTrue(self.written("languages", "elixir"))

    def test_url_must_be_the_source(self):
        fm = f"name: s\ndescription: \"d\"\napplies-to: any\nkind: style\nsource: {URL}"
        ok = self.draft(fm, "# S\n\n" + RULE.format(src=URL), "ok.md")
        bad = self.draft(fm, "# S\n\n" + RULE.format(src="elsewhere"), "bad.md")
        self.assertNotEqual(self.run_("--kind", "design", bad, "--source", URL, "--yes"), 0)
        self.assertFalse(self.written("design", "s"))
        self.assertEqual(self.run_("--kind", "design", ok, "--source", URL, "--yes"), 0)

    def test_new_language_needs_extensions(self):
        d = self.draft("name: elixir\ndescription: \"d\"\napplies-to: [elixir]", "# E\n\n" + RULE.format(src="s"))
        self.assertNotEqual(self.run_("--kind", "language", d, "--yes"), 0)
        self.assertFalse(self.written("languages", "elixir"))

    def test_guideline_has_fixed_sections_and_no_ids(self):
        fm = "name: g\ndescription: \"d\"\napplies-to: any"
        good = self.draft(fm, "# G\n\n## Use\n\nA.\n\n## Avoid\n\nB.\n", "g1.md")
        ided = self.draft(fm, "# G\n\n## Use\n\n### G-01 x\n**Severity**: hard\n\n## Avoid\n\nB.\n", "g2.md")
        self.assertNotEqual(self.run_("--kind", "guideline", ided, "--yes"), 0)
        self.assertFalse(self.written("guidelines", "g"))
        self.assertEqual(self.run_("--kind", "guideline", good, "--yes"), 0)

    def test_invalid_entry_is_not_left_and_existing_is_kept(self):
        d = self.draft("name: g\ndescription: \"d\"\napplies-to: any", "# G\n\n## Use\n\nA.\n")
        self.assertNotEqual(self.run_("--kind", "guideline", d, "--yes"), 0)
        self.assertFalse(self.written("guidelines", "g"))
        d = self.draft("name: g\ndescription: \"d\"\napplies-to: any", "# G\n\n## Use\n\nA.\n\n## Avoid\n\nB.\n")
        self.run_("--kind", "guideline", d, "--yes")
        d.write_text(d.read_text() + "\nmore\n")
        self.assertNotEqual(self.run_("--kind", "guideline", d, "--yes"), 0)
        self.assertNotIn("more", (self.home / "library/guidelines/g.md").read_text())


    def test_escaping_name_refused(self):
        d = self.draft("name: ../evil\ndescription: \"d\"\napplies-to: any", "# G\n\n## Use\n\nA.\n\n## Avoid\n\nB.\n")
        self.assertNotEqual(self.run_("--kind", "guideline", d, "--yes"), 0)
        self.assertFalse((self.home / "library" / "evil.md").exists())
        self.assertFalse((self.home / "library" / "guidelines" / "..").joinpath("evil.md").exists())

    def test_duplicate_id_refused_and_only_new_file_removed(self):
        fm = "description: \"d\"\napplies-to: any\nkind: style"
        zebra = self.draft("name: zebra\n" + fm, "# Z\n\n" + RULE.format(src="s"), "z.md")
        self.assertEqual(self.run_("--kind", "design", zebra, "--yes"), 0)
        alpha = self.draft("name: alpha\n" + fm, "# A\n\n" + RULE.format(src="s"), "a.md")
        self.assertNotEqual(self.run_("--kind", "design", alpha, "--yes"), 0)
        self.assertFalse(self.written("design", "alpha"))
        self.assertTrue(self.written("design", "zebra"))

    def test_kind_must_match_the_draft(self):
        base = "name: k\ndescription: \"d\"\napplies-to: any\n"
        for kind, front in (("design", "kind: bogus"), ("design", ""), ("guideline", "kind: style"), ("language", "kind: style\nextensions: [k]")):
            d = self.draft(base + front, "# K\n\n## Use\n\nA.\n\n## Avoid\n\nB.\n")
            self.assertNotEqual(self.run_("--kind", kind, d, "--yes"), 0, front)
            for f in ("languages", "design", "guidelines"):
                self.assertFalse(self.written(f, "k"))

    def test_new_failing_entry_next_to_valid_one(self):
        ok = self.draft("name: ok\ndescription: \"d\"\napplies-to: any", "# G\n\n## Use\n\nA.\n\n## Avoid\n\nB.\n", "ok.md")
        self.assertEqual(self.run_("--kind", "guideline", ok, "--yes"), 0)
        bad = self.draft("name: bad\ndescription: \"d\"\napplies-to: any", "# G\n\n## Use\n\nA.\n")
        self.assertNotEqual(self.run_("--kind", "guideline", bad, "--yes"), 0)
        self.assertFalse(self.written("guidelines", "bad"))
        self.assertTrue(self.written("guidelines", "ok"))

    def test_url_source_in_front_matter_needs_the_flag(self):
        d = self.draft(f"name: s\ndescription: \"d\"\napplies-to: any\nkind: style\nsource: {URL}", "# S\n\n" + RULE.format(src=URL))
        self.assertNotEqual(self.run_("--kind", "design", d, "--yes"), 0)
        self.assertFalse(self.written("design", "s"))


class SkillText(unittest.TestCase):
    def test_skill_gates_writes_on_confirmation(self):
        s = (ROOT / "skills/config/SKILL.md").read_text()
        for needle in ("entry.py", "--yes", "only after the user says yes", "extensions", "## Use", "diff"):
            self.assertIn(needle, s)


if __name__ == "__main__":
    unittest.main()
