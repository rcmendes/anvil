"""The resolver builds one effective rule set from preset, Library and project files."""
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "skills" / "config" / "scripts"))
import resolve  # noqa: E402


def rule(rid, text="Do it.", why="Because.", sev="judgement"):
    return f"### {rid} Title {rid}\n**Rule**: {text}\n**Why**: {why}\n**Severity**: {sev}\n\n"


def write(path: Path, front: str, body: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"---\n{front}\n---\n\n# T\n\n{body}")


class Resolver(unittest.TestCase):
    def setUp(self):
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(__import__("shutil").rmtree, tmp)
        self.shipped, self.lib, self.proj, self.out = tmp / "shipped", tmp / "lib", tmp / "proj", tmp / "out" / "ctx.md"
        write(self.shipped / "languages/kotlin.md", "name: kotlin\napplies-to: [kotlin]",
              rule("KT-01") + rule("KT-02") + rule("KT-03"))
        write(self.shipped / "languages/go.md", "name: go\napplies-to: [go]", rule("GO-01"))
        write(self.shipped / "design/hexagonal.md", "name: hexagonal\napplies-to: any", rule("HEX-01"))

    def run_(self, **kw):
        args = dict(shipped=self.shipped, library=self.lib, languages=["kotlin"], standards=[],
                    design=[], guidelines=[], out=self.out)
        args.update(kw)
        return resolve.resolve(**args)

    def ids(self):
        return [l.split()[1] for l in self.out.read_text().splitlines() if l.startswith("### ")]

    def test_library_replace_off_add(self):
        write(self.lib / "languages/kotlin.md", "name: kotlin\napplies-to: [kotlin]",
              rule("KT-01", text="Changed.") + rule("KT-02", why="Team choice.", sev="off") + rule("ME-01"))
        self.run_()
        self.assertEqual(self.ids(), ["KT-01", "KT-03", "ME-01"])
        self.assertIn("Changed.", self.out.read_text())

    def test_off_without_reason_names_rule(self):
        write(self.lib / "languages/kotlin.md", "name: kotlin\napplies-to: [kotlin]",
              "### KT-02 Title\n**Severity**: off\n")
        with self.assertRaisesRegex(resolve.ResolveError, "KT-02"):
            self.run_()

    def test_off_with_empty_why_names_rule(self):
        write(self.lib / "languages/kotlin.md", "name: kotlin\napplies-to: [kotlin]",
              "### KT-02 T\n**Why**:\n**Severity**: off\n")
        with self.assertRaisesRegex(resolve.ResolveError, "KT-02"):
            self.run_()

    def test_off_on_untitled_heading_is_honoured(self):
        write(self.lib / "languages/kotlin.md", "name: kotlin\napplies-to: [kotlin]",
              rule("KT-01") + "### KT-03\n**Why**: Team.\n**Severity**: off\n")
        self.run_()
        self.assertEqual(self.ids(), ["KT-01", "KT-02"])

    def test_missing_named_entries_skipped_and_reported(self):
        rep = self.run_(design=["hexagonal", "nope"], guidelines=["ghost"], standards=[self.proj / "gone.md"])
        self.assertEqual(rep.missing, ["design/nope", "guidelines/ghost", "project:gone.md"])
        self.assertIn("HEX-01", self.ids())

    def test_project_overrides_library_and_applies_to_filters(self):
        write(self.lib / "languages/kotlin.md", "name: kotlin\napplies-to: [kotlin]", rule("KT-01", text="Lib."))
        write(self.proj / "k.md", "name: k\napplies-to: [kotlin]", rule("KT-01", text="Proj.") + rule("P-1"))
        write(self.lib / "guidelines/go-style.md", "name: go-style\napplies-to: [go]", "Go prose.\n")
        write(self.lib / "guidelines/any-style.md", "name: any-style\napplies-to: any", "Any prose.\n")
        rep = self.run_(standards=[self.proj / "k.md"], guidelines=["go-style", "any-style"])
        text = self.out.read_text()
        self.assertIn("Proj.", text)
        self.assertNotIn("Lib.", text)
        self.assertNotIn("GO-01", text)
        self.assertIn("Any prose.", text)
        self.assertNotIn("Go prose.", text)
        self.assertEqual(rep.sources, ["preset:languages/kotlin", "library:languages/kotlin",
                                       "project:k.md", "library:guidelines/any-style"])

    def test_same_inputs_same_bytes(self):
        write(self.lib / "languages/kotlin.md", "name: kotlin\napplies-to: [kotlin]", rule("ME-01"))
        self.run_()
        first = self.out.read_bytes()
        self.out.unlink()
        self.run_()
        self.assertEqual(first, self.out.read_bytes())

    def test_no_library_uses_shipped_only(self):
        self.run_(library=None)
        self.assertEqual(self.ids(), ["KT-01", "KT-02", "KT-03"])


if __name__ == "__main__":
    unittest.main()
