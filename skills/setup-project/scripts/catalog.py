#!/usr/bin/env python3
"""List what the catalog offers a project and the machine defaults to recommend (ADR 0005). Read-only.

Prints JSON: `entries` (shipped plus Library, one per folder and name, only those whose `applies-to`
is `any` or names a detected language), `library` (false when the Library has no entry at all) and
`defaults` (the machine config's isolation and, for the detected languages, design and guidelines
names that are in `entries`). Standard library only.
"""
import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / "config/scripts"))
import machine  # noqa: E402
import resolve  # noqa: E402


def files(root):
    return [(f, p) for f in resolve.FOLDERS for p in sorted((root / f).glob("*.md"))] if root else []


def main(argv=None):
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("--language", action="append", default=[], help="a detected language; repeatable")
    a.add_argument("--shipped", default=str(HERE.parent.parent / "config/library"))
    n = a.parse_args(argv)
    base = machine.root()
    lib = files(base / "library")
    found = {}
    for origin, group in (("preset", files(Path(n.shipped))), ("library", lib)):
        for folder, p in group:
            fm, _ = resolve.split(p.read_text())
            if resolve.applies(fm, n.language):
                found.setdefault((folder, p.stem), {"folder": folder, "name": p.stem, "origins": [],
                                                   "description": fm.get("description", "").strip('"')})["origins"].append(origin)
    cfg = base / "config.yaml"
    iso, langs = machine.parse(cfg.read_text()) if cfg.is_file() else (None, {})
    pick = lambda folder, field: [x for lang in n.language for x in langs.get(lang, ([], []))[field]
                                  if (folder, x) in found]
    DESIGN, GUIDELINES = 0, 1  # positions in machine.parse's per-language pair
    defaults = {"isolation": iso, "design": pick("design", DESIGN), "guidelines": pick("guidelines", GUIDELINES)}
    for k in ("design", "guidelines"):
        defaults[k] = list(dict.fromkeys(defaults[k]))
    print(json.dumps({"library": bool(lib), "entries": list(found.values()), "defaults": defaults}, indent=2))


if __name__ == "__main__":
    main()
