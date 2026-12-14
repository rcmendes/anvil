#!/usr/bin/env python3
"""Create and update the machine config folder (ADR 0005), then validate it.

Root: $BEDROCK_HOME, else ~/.bedrock. Never overwrites or removes an existing entry; the only
rewrite is of config.yaml, and only when a flag changes a value. Standard library only.
"""
import argparse
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import resolve  # noqa: E402

ISOLATIONS = ("worktree", "branch")  # "current" is a one-run override, never an isolation (GLOSSARY)
NAME = re.compile(r"[\w][\w.-]*")
README = """# Bedrock machine config

Your bedrock preferences on this machine, kept outside any project.

- `config.yaml`: the machine defaults `/bedrock:setup-project` recommends (isolation, and per language the design profiles and guidelines you usually pick). A project may choose otherwise.
- `library/`: your own entries, in `languages/`, `design/` and `guidelines/`. Entries with a shipped name extend it by rule id.

Run `/bedrock:config` to change either. `BEDROCK_HOME` moves this folder. Guide: `docs/config.md` in the bedrock repo.
"""


def root():
    return Path(os.environ.get("BEDROCK_HOME") or Path.home() / ".bedrock")


def parse(text):
    """Read back the config.yaml this script writes: (isolation, {language: (design, guidelines)})."""
    iso = re.search(r"^isolation: (\w+)$", text, re.M)
    langs = {m[1]: (lst(m[2]), lst(m[3])) for m in re.finditer(
        r"^  ([\w.-]+):\n    design: \[(.*?)\]\n    guidelines: \[(.*?)\]$", text, re.M)}
    return iso[1] if iso else ISOLATIONS[0], langs


def lst(s):
    return [x.strip() for x in s.split(",") if x.strip()]


def render(iso, langs):
    out = f"isolation: {iso}\nlanguages:\n" if langs else f"isolation: {iso}\nlanguages: {{}}\n"
    for lang, (design, guide) in sorted(langs.items()):
        out += f"  {lang}:\n    design: [{', '.join(design)}]\n    guidelines: [{', '.join(guide)}]\n"
    return out


def put_once(path, text):
    if not path.exists():
        path.write_text(text)


def main(argv=None):
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("--isolation")
    a.add_argument("--language")
    a.add_argument("--design", default="")
    a.add_argument("--guideline", default="")
    n = a.parse_args(argv)
    names = [n.language] if n.language else []
    names += lst(n.design) + lst(n.guideline)
    if n.isolation is not None and n.isolation not in ISOLATIONS:
        a.error(f"unknown isolation `{n.isolation}`; use one of {', '.join(ISOLATIONS)}")
    if (n.design or n.guideline) and not n.language:
        a.error("--design and --guideline need --language")
    if bad := [x for x in names if not NAME.fullmatch(x)]:
        a.error(f"unsafe name {bad[0]!r}: use letters, digits, `-`, `_` and `.`")

    base = root()
    for d in ("languages", "design", "guidelines"):
        (base / "library" / d).mkdir(parents=True, exist_ok=True)
    put_once(base / "README.md", README)
    put_once(base / "config.yaml", render(ISOLATIONS[0], {}))
    cfg = base / "config.yaml"
    current = cfg.read_text()
    iso, langs = parse(current)
    if n.isolation or n.language:
        if render(iso, langs) != current:
            a.error(f"{cfg} has hand edits this script would drop; change it by hand")
        langs = {**langs, **({n.language: (lst(n.design), lst(n.guideline))} if n.language else {})}
        text = render(n.isolation or iso, langs)
        if text != current:
            cfg.write_text(text)

    problems, notes = resolve.check(Path(resolve.__file__).resolve().parent.parent / "library", base / "library")
    iso = re.search(r"^isolation: *(.*?) *$", cfg.read_text(), re.M)
    if iso and iso[1] not in ISOLATIONS:
        line = cfg.read_text()[:iso.start()].count("\n") + 1
        problems.append((cfg, line, f"unknown isolation `{iso[1]}`; use one of {', '.join(ISOLATIONS)}"))
    print(f"machine config: {base}")
    print("validation: ok" if not problems else f"validation: {len(problems)} problem{'s' * (len(problems) != 1)}")
    for path, line, msg in problems:
        print(f"  {path}:{line}: {msg}" if line else f"  {path}: {msg}")
    for note in notes:
        print(f"  note: {note}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
