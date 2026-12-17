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

COMMENT = re.compile(r"<!--.*?-->", re.S)
# `/anvil:<name>`: a plugin-qualified reference.
QUALIFIED = re.compile(r"(?<![\w/.:<>-])/anvil:([a-z][a-z0-9-]*)")
# `/<name>`: a bare reference. Not part of a path (`src/triage/x`, `/prototype/<name>`) or a file name.
BARE = re.compile(r"(?<![\w/.:<>~$-])/([a-z][a-z0-9-]*)(?![\w/:-]|\.\w)")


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


def problems(text: str, folders: set, bare_names: set) -> list:
    text = COMMENT.sub("", text)
    found = []
    for name in QUALIFIED.findall(text):
        if name not in folders:
            found.append(f"/anvil:{name} names a skill that is not in skills/")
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


if __name__ == "__main__":
    unittest.main()
