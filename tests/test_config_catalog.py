"""The shipped catalog lives in the config skill; the skills that read it name real files."""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
S = ROOT / "skills"
LIB = S / "config" / "library"
READERS = ("standards-review", "setup-project", "doctor")
CROSS = re.compile(r"`(\.\./config/library/[\w./<>-]+)`")


def front(path: Path) -> dict:
    m = re.match(r"---\n(.*?)\n---\n", path.read_text(), re.S)
    assert m, f"{path.name}: missing front matter"
    return dict(l.split(":", 1) for l in m.group(1).splitlines() if ":" in l)


class Catalog(unittest.TestCase):
    def test_shipped_files_have_front_matter(self):
        files = sorted((LIB / "languages").glob("*.md")) + sorted((LIB / "design").glob("*.md"))
        self.assertEqual(len(files), 6)
        for f in files:
            with self.subTest(file=f.name):
                fm = {k.strip(): v.strip() for k, v in front(f).items()}
                self.assertEqual(fm["name"], f.stem)
                # no YAML parser in the stdlib: a plain scalar with ": " is invalid YAML, so require quotes
                self.assertRegex(fm["description"], r'^"[^"]+"$')
                if f.parent.name == "design":
                    self.assertIn(fm["kind"], ("style", "pattern"))
                    self.assertEqual(fm["applies-to"], "any")
                else:
                    self.assertEqual(fm["applies-to"], f"[{f.stem}]")
                    self.assertRegex(fm["extensions"], r"^\[\w+(, \w+)*\]$")

    def test_format_states_id_never_reused(self):
        text = (LIB / "format.md").read_text()
        self.assertIn("never reused", text)
        self.assertIn("retired", text)

    def test_old_location_is_gone(self):
        self.assertFalse((S / "standards-review" / "format.md").exists())
        self.assertFalse((S / "standards-review" / "presets").exists())
        self.assertFalse((S / "standards-review" / "design").exists())

    def test_readers_name_existing_files(self):
        for r in READERS:
            text = (S / r / "SKILL.md").read_text()
            refs = set(CROSS.findall(text))
            self.assertIn("../config/library/format.md", refs, r)
            for ref in refs:
                if "<" not in ref:
                    with self.subTest(skill=r, ref=ref):
                        self.assertTrue((S / r / ref).resolve().exists())
