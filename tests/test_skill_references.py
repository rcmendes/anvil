"""Every skill reference in skills/ names a command the installed plugin has (ISSUES-15).

A reference to a skill the plugin carries reads `/anvil:<name>`. A bare `/<name>` for a vendored skill
(or for the upstream skill it replaces) points at a command the plugin does not have.
"""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILLS_DIR = ROOT / "skills"

# A comment that only holds `anvil:<name>` or `/anvil:<name>` is a region marker (`<!-- /anvil:table -->`), not a
# reference. Any other comment keeps its text checked: only its `<!--` and `-->` markers are dropped.
MARKER = re.compile(r"<!--\s*/?anvil:[a-z][a-z0-9-]*\s*-->")
COMMENT_MARKS = re.compile(r"<!--|-->")
# `anvil:<name>` or `/anvil:<name>`: a plugin-qualified reference. A `:<word>` after it is a key, not a name.
QUALIFIED = re.compile(r"(?<![\w/.:<-])/?anvil:([a-z][a-z0-9-]*)(?![\w-]|:\w)")
# `/<name>`: a bare reference. Not part of a path (`src/triage/x`, `/prototype/<name>`) or a file name.
BARE = re.compile(r"(?<![\w/.:<~$-])/([a-z][a-z0-9-]*)(?![\w/-]|:\w|\.\w)")


def skill_folders() -> set:
    return {p.parent.name for p in SKILLS_DIR.glob("*/SKILL.md")}


def skill_names_with_a_command(lock: dict) -> set:
    """Names that would be a skill command if written bare: carried folders, vendored skills, and the
    upstream skills Anvil's own replace or renamed."""
    names = set(lock["skills"]) | set(lock["adapted"]) | set(lock["adapted"].values())
    names |= {entry["upstream_path"].rsplit("/", 1)[-1] for entry in lock["skills"].values()}
    return names


def is_scanned(relative: Path, lock: dict) -> bool:
    """A path under skills/ is checked unless its folder is a vendored skill the lock records as upstream-owned
    (ADR 0008: Anvil's own skills refer to vendored skills as `/anvil:<name>`; upstream text is not edited)."""
    entry = lock["skills"].get(relative.parts[0]) if len(relative.parts) > 1 else None
    return not (entry and entry["owner"] == "upstream")


def stock_references(text: str, folders: set) -> list:
    """`stock` before the name of a shipped skill: a user sees `/anvil:<name>`, never "stock"."""
    names = "|".join(sorted(map(re.escape, folders), key=len, reverse=True))
    pattern = re.compile(rf"\bstock\s+[`'\"]?({names})(?![\w-])", re.IGNORECASE)
    return [f"{m.group(0)!r} calls a shipped skill stock; write /anvil:{m.group(1).lower()}"
            for m in pattern.finditer(text)]


def problems(text: str, folders: set, bare_names: set) -> list:
    text = COMMENT_MARKS.sub(" ", MARKER.sub(" ", text))
    found = []
    for match in QUALIFIED.finditer(text):
        if match.group(1) not in folders:
            found.append(f"{match.group(0)} names a skill that is not in skills/")
    for name in BARE.findall(text):
        if name in bare_names | folders:
            found.append(f"/{name} is a bare reference; write /anvil:{name}")
    return found


class Checker(unittest.TestCase):
    FOLDERS = {"tdd", "ship"}
    BARE = {"tdd", "ship", "ask-matt"}

    def test_a_qualified_reference_to_a_missing_skill_is_reported(self):
        self.assertEqual(problems("run `/anvil:nope`", self.FOLDERS, self.BARE),
                         ["/anvil:nope names a skill that is not in skills/"])

    def test_a_qualified_reference_to_a_present_skill_passes(self):
        self.assertEqual(problems("run `/anvil:tdd` then /anvil:ship.", self.FOLDERS, self.BARE), [])

    def test_a_bare_reference_is_reported(self):
        self.assertEqual(problems("run `/tdd`", self.FOLDERS, self.BARE),
                         ["/tdd is a bare reference; write /anvil:tdd"])

    def test_a_bare_reference_to_an_upstream_only_skill_is_reported(self):
        self.assertEqual(len(problems("see `/ask-matt`", self.FOLDERS, self.BARE)), 1)

    def test_paths_comment_markers_and_upstream_names_in_prose_pass(self):
        text = "route `/tdd/<name>`, src/ship/x.ts, <!-- /anvil:table -->, the upstream `ask-matt` skill"
        self.assertEqual(problems(text, self.FOLDERS, self.BARE), [])


class Stricter(unittest.TestCase):
    FOLDERS = Checker.FOLDERS
    BARE = Checker.BARE

    def check(self, text):
        return problems(text, self.FOLDERS, self.BARE)

    def test_a_namespaced_name_without_a_slash_is_checked(self):
        self.assertEqual(self.check("run the `anvil:nope` skill"),
                         ["anvil:nope names a skill that is not in skills/"])
        self.assertEqual(self.check("run the `anvil:tdd` skill, `anvil:feat:01-x` keys, a/anvil:nope"), [])

    def test_a_bare_reference_followed_by_a_colon_is_reported(self):
        self.assertEqual(self.check("run /tdd: then stop"), ["/tdd is a bare reference; write /anvil:tdd"])
        self.assertEqual(self.check("see /anvil:nope: gone"),
                         ["/anvil:nope names a skill that is not in skills/"])

    def test_a_reference_right_after_a_closing_tag_is_checked(self):
        self.assertEqual(self.check("<code>/tdd</code>"), ["/tdd is a bare reference; write /anvil:tdd"])
        self.assertEqual(self.check("<code>/anvil:nope</code>"),
                         ["/anvil:nope names a skill that is not in skills/"])

    def test_references_inside_comments_are_checked(self):
        self.assertEqual(self.check("<!-- see /tdd -->"), ["/tdd is a bare reference; write /anvil:tdd"])
        self.assertEqual(self.check("<!-- see /anvil:nope -->"),
                         ["/anvil:nope names a skill that is not in skills/"])

    def test_a_stray_comment_opener_does_not_hide_text_up_to_a_later_closer(self):
        self.assertEqual(self.check("a <!-- stray\nrun /tdd\nmore\n<!-- end -->"),
                         ["/tdd is a bare reference; write /anvil:tdd"])

    def test_the_repo_s_comment_markers_pass(self):
        self.assertEqual(self.check("<!-- anvil:table --> rows <!-- /anvil:table -->"), [])


class Stock(unittest.TestCase):
    FOLDERS = {"code-review", "retro"}
    BARE = Checker.BARE

    def check(self, text):
        return stock_references(text, self.FOLDERS)

    def test_stock_before_a_skill_folder_name_is_reported(self):
        self.assertEqual(len(self.check("stock `code-review` still runs")), 1)
        self.assertEqual(len(self.check("The stock `retro` stays")), 1)
        self.assertEqual(len(self.check("a Stock code-review skill")), 1)

    def test_stock_elsewhere_passes(self):
        self.assertEqual(self.check("the stock ones, a stock phrase, stock `nope`"), [])
        self.assertEqual(self.check("run `/anvil:retro` and stock up"), [])


class Scope(unittest.TestCase):
    LOCK = {"skills": {"teach": {"owner": "upstream"}, "triage": {"owner": "anvil"}}}

    def test_an_upstream_owned_folder_is_not_scanned(self):
        self.assertFalse(is_scanned(Path("teach/SKILL.md"), self.LOCK))
        self.assertFalse(is_scanned(Path("teach/sub/x.md"), self.LOCK))

    def test_an_anvil_owned_or_unlocked_folder_is_scanned(self):
        self.assertTrue(is_scanned(Path("triage/SKILL.md"), self.LOCK))
        self.assertTrue(is_scanned(Path("ship/SKILL.md"), self.LOCK))
        self.assertTrue(is_scanned(Path("harnesses.md"), self.LOCK))


class Repo(unittest.TestCase):
    def test_no_skill_text_has_a_bare_or_dangling_skill_reference(self):
        lock = json.loads((ROOT / "skills.lock.json").read_text())
        folders, bare = skill_folders(), skill_names_with_a_command(lock)
        self.assertGreaterEqual(len(folders), 10)
        for path in sorted(p for p in SKILLS_DIR.rglob("*") if p.is_file()):
            if not is_scanned(path.relative_to(SKILLS_DIR), lock):
                continue
            try:
                text = path.read_text()
            except UnicodeDecodeError:
                continue
            with self.subTest(file=str(path.relative_to(ROOT))):
                self.assertEqual(problems(text, folders, bare), [])


    def test_no_skill_calls_a_shipped_skill_stock(self):
        folders = skill_folders()
        for path in sorted(SKILLS_DIR.glob("*/SKILL.md")):
            with self.subTest(file=str(path.relative_to(ROOT))):
                self.assertEqual(stock_references(path.read_text(), folders), [])


if __name__ == "__main__":
    unittest.main()
