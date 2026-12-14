#!/usr/bin/env python3
"""Build the effective rule set of one context (ADR 0005, format.md "Overriding").

Merges the shipped preset, the Library and the project's standards files by rule
id, in that order, and writes one Markdown file. Standard library only.
"""
import argparse
import json
import os
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

ISOLATIONS = ("worktree", "branch")  # "current" is a one-run override, never an isolation (GLOSSARY)
HEADING = re.compile(r"^### (\S+)(?=[ \t]|$)", re.M)


def root():
    """The machine config folder: $BEDROCK_HOME (empty counts as unset), else ~/.bedrock. The one definition."""
    return Path(os.environ.get("BEDROCK_HOME") or Path.home() / ".bedrock")


class ResolveError(Exception):
    pass


@dataclass
class Report:
    sources: list = field(default_factory=list)
    missing: list = field(default_factory=list)


def split(text):
    """Return (front matter dict, body)."""
    m = re.match(r"---\n(.*?)\n---\n", text, re.S)
    if not m:
        return {}, text
    fm = {k.strip(): v.strip() for k, v in (l.split(":", 1) for l in m.group(1).splitlines() if ":" in l)}
    return fm, text[m.end():]


def applies(fm, languages):
    # a missing applies-to never means "any"; project files may have no front matter at all
    value = fm.get("applies-to")
    if value is None:
        return None
    return value == "any" or bool(set(re.findall(r"\w+", value)) & set(languages))


def rules(body, label):
    """Yield (id, block) for each ### rule; an `off` rule yields (id, None)."""
    parts = HEADING.split(body)
    for rid, block in zip(parts[1::2], parts[2::2]):
        sev = re.search(r"\*\*Severity\*\*:\s*(\w+)", block)
        if sev and sev.group(1) == "off":
            if not re.search(r"\*\*Why\*\*:[ \t]*\S", block):
                raise ResolveError(f"{label}: rule {rid} is switched off without a reason")
            yield rid, None
        else:
            yield rid, f"### {rid}" + block.rstrip() + "\n"


def resolve(shipped, library, languages, standards, design, guidelines, out):
    """Write the effective rule set to `out`; return a Report. `library` may be None."""
    report, merged, prose = Report(), {}, []
    roots = [("preset", Path(shipped))] + ([("library", Path(library))] if library else [])

    def load(origin, path, label):
        fm, body = split(path.read_text())
        ok = applies(fm, languages)
        if ok is False or (ok is None and origin != "project"):
            return
        report.sources.append(label)
        return body

    def take(origin, path, label):
        body = load(origin, path, label)
        if body is not None:
            for rid, block in rules(body, label):
                if block is None:
                    merged.pop(rid, None)
                else:
                    merged[rid] = block

    for origin, root in roots:
        for lang in languages:
            p = root / "languages" / f"{lang}.md"
            if p.is_file():
                take(origin, p, f"{origin}:languages/{lang}")
    for name in design:
        found = [(o, r / "design" / f"{name}.md") for o, r in roots if (r / "design" / f"{name}.md").is_file()]
        if not found:
            report.missing.append(f"design/{name}")
        for origin, p in found:
            take(origin, p, f"{origin}:design/{name}")
    for p in map(Path, standards):
        if p.is_file():
            take("project", p, f"project:{p.name}")
        else:
            report.missing.append(f"project:{p.name}")
    for name in guidelines:
        found = [(o, r / "guidelines" / f"{name}.md") for o, r in roots if (r / "guidelines" / f"{name}.md").is_file()]
        if not found:
            report.missing.append(f"guidelines/{name}")
        for origin, p in found[-1:]:  # a Library guideline replaces a shipped one of the same name
            body = load(origin, p, f"{origin}:guidelines/{name}")
            if body is not None:
                prose.append(f"### Guideline: {name}\n\n{body.strip()}\n")

    report.missing.sort()
    lines = ["# Effective standards", "", "Sources:", *[f"- {s}" for s in report.sources]]
    if report.missing:
        lines += ["", "Not on this machine, skipped:", *[f"- {m}" for m in report.missing]]
    text = "\n".join(lines) + "\n\n## Rules\n\n" + "\n".join(merged.values())
    if prose:
        text += "\n## Guidelines\n\n" + "\n".join(prose)
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text)
    return report


FOLDERS = ("languages", "design", "guidelines")
GUIDELINE_SECTIONS = ("Use", "Avoid")  # shortcut: ADR 0005 leaves guideline sections open; fix here when it names them


def check(shipped, library):
    """Validate the machine config; read-only. Return (problems, notes).

    A problem is (path, line or None, message). `library` may be None or absent: a note, not a problem.
    """
    problems, notes = [], []
    if not library or not Path(library).is_dir():
        return problems, ["no machine config library on this machine; nothing to check"]
    library = Path(library)
    shipped_ids = {m for f in Path(shipped).glob("*/*.md") for m in re.findall(r"^### (\S+)", f.read_text(), re.M)}
    seen = set()
    for folder in FOLDERS:
        for path in sorted((library / folder).glob("*.md")):
            def bad(line, msg):
                problems.append((path, line, msg))
            if not str(path.resolve()).startswith(str((library / folder).resolve()) + os.sep):
                bad(None, "resolves outside the folder")
                continue
            lines = path.read_text().splitlines()
            end = lines[1:].index("---") + 1 if lines[:1] == ["---"] and "---" in lines[1:] else 0
            if not end:
                bad(1, "missing front matter")
                continue
            fm = {}
            for n, l in enumerate(lines[1:end], 2):
                if ":" in l:
                    k, v = l.split(":", 1)
                    fm[k.strip()] = (n, v.strip())
            n, name = fm.get("name", (1, path.stem))
            if "/" in name or "\\" in name or ".." in name:
                bad(n, f"entry name `{name}` escapes the folder")
            n, at = fm.get("applies-to", (1, None))
            if not (at == "any" or (at and re.fullmatch(r"\[[^\[\]]*\]", at))):
                bad(n, f"applies-to must be `any` or a list, got `{at}`" if at else "applies-to must be `any` or a list, got nothing")
            body = lines[end + 1:]
            if folder == "guidelines":
                for sec in GUIDELINE_SECTIONS:
                    if f"## {sec}" not in body:
                        bad(None, f"missing section `## {sec}`")
                continue
            heads = [i for i, l in enumerate(body) if HEADING.match(l)]
            for a, b in zip(heads, heads[1:] + [len(body)]):
                rid, block, ln = HEADING.match(body[a]).group(1), "\n".join(body[a:b]), end + 2 + a
                if rid in seen:
                    bad(ln, f"duplicate rule id {rid}")
                seen.add(rid)
                off = re.search(r"\*\*Severity\*\*:\s*off\b", block)
                if off and rid not in shipped_ids:
                    bad(ln, f"{rid} is switched off but is not in the shipped preset")
                for field_ in ("Why", "Severity") if off else ("Rule", "Why", "Severity"):
                    if not re.search(rf"\*\*{field_}\*\*:[ \t]*\S", block):
                        bad(ln, f"rule {rid} lacks **{field_}**")
    return problems, notes


def check_machine(shipped, library):
    """What `/bedrock:config` and `doctor` both validate: the Library, then `config.yaml` beside it.

    A missing config.yaml is fine. Returns (problems, notes) like `check`.
    """
    problems, notes = check(shipped, library)
    cfg = Path(library).parent / "config.yaml" if library else None
    if cfg and cfg.is_file():
        text = cfg.read_text()
        iso = re.search(r"^isolation: *(.*?) *$", text, re.M)
        if iso and iso[1] not in ISOLATIONS:
            problems.append((cfg, text[:iso.start()].count("\n") + 1,
                             f"unknown isolation `{iso[1]}`; use one of {', '.join(ISOLATIONS)}"))
    return problems, notes


def main(argv=None):
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("--check", action="store_true", help="validate the machine config (read-only)")
    a.add_argument("--out")
    a.add_argument("--language", action="append", default=[])
    a.add_argument("--design", action="append", default=[])
    a.add_argument("--guideline", action="append", default=[])
    a.add_argument("--standards", action="append", default=[])
    a.add_argument("--shipped", default=str(Path(__file__).resolve().parent.parent / "library"))
    a.add_argument("--library", help="default: $BEDROCK_HOME/library or ~/.bedrock/library")
    n = a.parse_args(argv)
    lib = Path(n.library) if n.library else root() / "library"
    if n.check:
        problems, notes = check_machine(n.shipped, lib)
        for note in notes:
            print(f"note: {note}")
        for path, line, msg in problems:
            print(f"{path}:{line}: {msg}" if line else f"{path}: {msg}")
        return 1 if problems else 0
    if not n.out:
        a.error("--out is required")
    try:
        r = resolve(n.shipped, lib if lib.is_dir() else None, n.language, n.standards, n.design, n.guideline, n.out)
    except ResolveError as e:
        sys.exit(f"error: {e}")
    print(json.dumps({"sources": r.sources, "missing": r.missing}))


if __name__ == "__main__":
    sys.exit(main())
