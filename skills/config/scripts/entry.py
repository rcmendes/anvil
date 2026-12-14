#!/usr/bin/env python3
"""Write one drafted Library entry (ADR 0005). Without --yes it only shows the draft.

The draft is a Markdown file with front matter. The entry lands in
$BEDROCK_HOME/library/<folder>/<name>.md, is validated with resolve.check, and is
removed again if it fails. An existing entry is never overwritten. Standard library only.
"""
import argparse
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import resolve  # noqa: E402

FOLDER = {"language": "languages", "design": "design", "guideline": "guidelines"}


def fail(msg):
    print(f"error: {msg}", file=sys.stderr)
    return 1


def main(argv=None):
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("draft")
    a.add_argument("--kind", required=True, choices=FOLDER)
    a.add_argument("--source", help="URL the draft came from; every rule must cite it")
    a.add_argument("--yes", action="store_true", help="the user confirmed the draft")
    n = a.parse_args(argv)
    shipped = Path(__file__).resolve().parent.parent / "library"
    root = Path(os.environ.get("BEDROCK_HOME") or Path.home() / ".bedrock")
    text = Path(n.draft).read_text()
    fm, body = resolve.split(text)
    name = fm.get("name", "")
    if not re.fullmatch(r"[\w.-]+", name) or ".." in name:
        return fail("the draft needs a plain `name` in its front matter")
    kind = fm.get("kind")
    if n.kind == "design" and kind not in ("style", "pattern"):
        return fail("a design entry needs `kind: style` or `kind: pattern` in its front matter")
    if n.kind != "design" and kind not in (None, n.kind):
        return fail(f"front matter `kind: {kind}` does not match --kind {n.kind}")
    if n.kind == "language" and not (shipped / "languages" / f"{name}.md").is_file() and not fm.get("extensions"):
        return fail(f"`{name}` has no shipped preset: its front matter needs `extensions`")
    if n.kind == "guideline" and re.search(r"^### |\*\*Severity\*\*", body, re.M):
        return fail("a guideline has fixed sections, no rule ids or severities")
    if not n.source and fm.get("source", "").startswith(("http://", "https://")):
        return fail("front matter `source` is a URL: pass it as --source so every rule is checked against it")
    if n.source:
        if fm.get("source") != n.source:
            return fail("front matter `source` must be the URL")
        cites = re.findall(r"^\*\*Source\*\*:[ \t]*(.*)$", body, re.M)
        if n.kind != "guideline" and (not cites or any(c.strip() != n.source for c in cites) or len(cites) != len(re.findall(r"^### ", body, re.M))):
            return fail("every rule's **Source** must be the URL")
    target = root / "library" / FOLDER[n.kind] / f"{name}.md"
    if not n.yes:
        if target.exists():
            return fail(f"{target} already exists; entries are never overwritten")
        print(f"Draft for {target} (nothing written; confirm to write):\n\n{text}")
        return 0
    target.parent.mkdir(parents=True, exist_ok=True)
    try:
        with open(target, "x") as f:  # exclusive: never overwrites
            f.write(text)
    except FileExistsError:
        return fail(f"{target} already exists; entries are never overwritten")
    problems, _ = resolve.check(shipped, root / "library")
    ids = re.findall(r"^### (\S+)", body, re.M)
    # a duplicate id is reported on the later file, so also claim problems that name our ids
    mine = [p for p in problems if p[0] == target or any(re.search(rf"(?<!\S){re.escape(i)}(?!\S)", p[2]) for i in ids)]
    if mine:
        target.unlink()
        for _, line, msg in mine:
            print(f"{target}:{line}: {msg}" if line else f"{target}: {msg}", file=sys.stderr)
        return 1
    print(f"wrote {target}\nvalidation: ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
