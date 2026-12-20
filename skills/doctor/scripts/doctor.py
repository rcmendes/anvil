#!/usr/bin/env python3
"""Diagnose a anvil project and the machine config (ADR 0006). Read-only; standard library only.

Project scope: `docs/agents/layout.md` and its sibling files, the workspace and glossary maps, the
tracker adapter copies, the Board's members, `.gitignore`, and the presets, design profiles and
guidelines the layout names. Machine scope: the helper's `--check` (skills/config/scripts/resolve.py).
A problem is (path, line or None, message); a note is a string.
"""
import argparse
import importlib.util
import json
import os
import posixpath
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TOPOLOGIES = ("single", "monorepo", "multi-repo")
LAYOUT = "docs/agents/layout.md"


def _resolver():
    spec = importlib.util.spec_from_file_location("resolve", HERE.parent.parent / "config/scripts/resolve.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


RESOLVE = _resolver()


def _lockfile():
    spec = importlib.util.spec_from_file_location("lockfile", HERE / "lockfile.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


LOCKFILE = _lockfile()
HARNESSES = ("claude", "codex", "devin")  # the same list as loop_settings.HARNESSES, which is not loaded here (it needs the gate script)
CAPABILITY_MAP = "harnesses.md"


def _loop_settings():
    spec = importlib.util.spec_from_file_location("loop_settings", HERE.parent.parent / "setup-project/scripts/loop_settings.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


PLUGIN = HERE.parent.parent.parent
GATE = "skills/implement/scripts/gate.py"
GATE_PIN = "skills/doctor/gate.sha256"  # the gate script's hash as shipped; a maintainer re-records it with the gate
AGENTS = ("implementer", "checker", "merger")
AGENTS_DIR = "agents"


def scalar(v):
    v = v.strip()
    if v.startswith("[") and v.endswith("]"):
        return [x.strip().strip("\"'") for x in v[1:-1].split(",") if x.strip()]
    return v.strip("\"'")


def parse(lines):
    """Read the YAML subset anvil writes: scalars, inline lists, and lists of flat mappings.

    shortcut: no multi-line scalars, anchors or nested mappings; fix here if `layout.md` ever needs them.
    """
    out, key, cur = {}, None, None
    for raw in lines:
        line = re.sub(r"(^|\s)#.*$", "", raw).rstrip()
        if not line.strip() or line.strip() == "---":
            continue
        s = line.strip()
        if not line[0].isspace():
            k, _, v = line.partition(":")
            key, cur = k.strip(), None
            out[key] = scalar(v) if v.strip() else None
        elif s.startswith("- "):
            s = s[2:].strip()
            if out.get(key) is None:
                out[key] = []
            if re.match(r"[\w-]+:(\s|$)", s):
                k, _, v = s.partition(":")
                cur = {k.strip(): scalar(v)}
                out[key].append(cur)
            else:
                cur = None
                out[key].append(scalar(s))
        elif cur is not None and ":" in s:
            k, _, v = s.partition(":")
            cur[k.strip()] = scalar(v)
    return out


def front_matter(text):
    m = re.match(r"---\n(.*?)\n---", text, re.S)
    return parse(m.group(1).splitlines()) if m else {}


def norm(p):
    return posixpath.normpath(p.strip().replace("\\", "/")) if p else ""


def map_entries(text):
    """`- name: glossary/path.md, adr/path/` lines of GLOSSARY-MAP.md -> {name: (glossary, adr)}.

    shortcut: only bullet or table lines of that shape; a freer prose map is read as having no entries.
    """
    out = {}
    for line in text.splitlines():
        m = re.match(r"^\s*(?:[-*|]\s*)?[*`]*([\w.-]+)[*`]*\s*[:|]\s*(.*)$", line)
        if not m:
            continue
        toks = [t.strip("`()*|") for t in re.split(r"[,\s|]+", m.group(2))]
        paths = [t for t in toks if "/" in t or t.endswith(".md")]
        out[m.group(1)] = (next((norm(t) for t in paths if t.endswith(".md")), None),
                           next((norm(t) for t in paths if not t.endswith(".md")), None))
    return out


def check_project(root, shipped, library, board=None, plugin=PLUGIN, harness=None):
    """Return (problems, notes) for the project whose `docs/agents/` lives under `root`.

    `library` is the machine Library folder or None; `board` the Board's member paths or None
    when they are unknown (the check is then skipped). `plugin` is the installed anvil plugin
    folder and `harness` the one running (`claude`, `codex`, `devin`) or None when unknown.
    """
    root, shipped, plugin = Path(root), Path(shipped), Path(plugin)
    problems, notes = [], []
    roots = [shipped] + ([Path(library)] if library and Path(library).is_dir() else [])
    layout_path = root / LAYOUT

    def bad(path, msg, line=None):
        problems.append((Path(path), line, msg))

    if not layout_path.is_file():
        bad(layout_path, "missing; run /anvil:setup-project")
        return problems, notes
    fm = front_matter(layout_path.read_text())
    topology, isolation = fm.get("topology"), fm.get("isolation")
    if topology not in TOPOLOGIES:
        bad(layout_path, f"topology must be one of {', '.join(TOPOLOGIES)}, got `{topology}`")
    if isolation not in RESOLVE.ISOLATIONS:
        bad(layout_path, f"isolation must be `worktree` or `branch`, got `{isolation}`; run /anvil:setup-project")

    for name in ("domain.md", "issue-tracker.md"):
        if not (root / "docs/agents" / name).is_file():
            bad(root / "docs/agents" / name, "missing; run /anvil:setup-project")

    contexts = fm.get("contexts") or []
    if topology in ("monorepo", "multi-repo") and not contexts:
        bad(layout_path, f"{topology} needs `contexts`")
    repos = {c.get("name"): root / c.get("path", ".") for c in contexts} if topology == "multi-repo" else {}
    for name, path in repos.items():
        if not (path / ".git").exists():
            bad(layout_path, f"repo `{name}`: {path} does not exist or has no .git")

    for who, scope in ([("", fm)] if topology == "single" else [(f"context `{c.get('name')}`: ", c) for c in contexts]):
        if not scope.get("verify"):
            notes.append(f"{who}no `verify` command in layout.md; /anvil:setup-project asks for one")
    for key in ("standards", "design"):
        if key not in fm and not any(key in c for c in contexts):
            notes.append(f"layout.md has no `{key}` key; /anvil:setup-project asks for it")

    _maps(root, topology, fm, contexts, bad)
    for who, scope in [("", fm)] + [(f"context `{c.get('name')}`: ", c) for c in contexts]:
        _names(root, roots, scope, who, layout_path, bad, notes)

    repo_dirs = [p for p in (repos.values() if topology == "multi-repo" else [root]) if p.is_dir()]
    if isolation == "worktree":
        for repo in repo_dirs:
            ignore = repo / ".gitignore"
            lines = [l.strip().lstrip("/") for l in ignore.read_text().splitlines()] if ignore.is_file() else []
            if not {".worktrees", ".worktrees/"} & set(lines):
                bad(ignore, "does not ignore `.worktrees/`; /anvil:setup-project offers to add it")

    _adapters(root, bad, notes)
    _vendored(root, bad)
    _loop(root, plugin, harness, layout_path, bad, notes)
    if (root / "docs/agents/work-tracking.md").is_file() and board is not None:
        members = {os.path.realpath(b) for b in board}
        for repo in repo_dirs:
            if os.path.realpath(repo) not in members:
                bad(layout_path, f"repo {repo} is not a member of the Board; run `orbit repo add {repo}`")
    return problems, notes


def _loop(root, plugin, harness, layout_path, bad, notes):
    """The loop's parts (ADR 0009): the gate script, its settings in layout.md, the agent definitions."""
    _gate(plugin, bad, notes)
    _settings(root, layout_path, bad, notes)
    _agents(plugin, harness, bad, notes)


def _gate(plugin, bad, notes):
    gate, pin = plugin / GATE, plugin / GATE_PIN
    if not gate.is_file():
        bad(gate, "the gate script is missing; reinstall the anvil plugin")
    elif not pin.is_file():
        notes.append(f"not run: no recorded fingerprint of the gate script ({GATE_PIN} is missing)")
    elif LOCKFILE.hash_file(gate) != pin.read_text().strip():
        bad(gate, f"the gate script changed from its recorded fingerprint ({GATE_PIN}); reinstall the anvil plugin, "
                  "or if the change is intended the maintainer records the new hash")


def _settings(root, layout_path, bad, notes):
    try:
        found = _loop_settings().settings(root, "claude")  # only `missing` and `invalid` are read; neither depends on the harness
    except ImportError:  # loop_settings imports the gate script, which may be the thing that is missing
        notes.append("not run: the loop settings are read with the gate script, which cannot be loaded")
        return
    for key in found["missing"]:
        notes.append(f"`{key}` is not set in layout.md; the loop uses its default")
    for key in found["invalid"]:
        bad(layout_path, f"`{key}` has an invalid value; the loop uses its default (/anvil:setup-project asks again)")


def _agents(plugin, harness, bad, notes):
    if harness is None:
        notes.append("not run: agent definitions are checked on Claude Code only and no --harness was given")
    elif harness == "claude":
        for name in AGENTS:
            if not (plugin / AGENTS_DIR / f"{name}.md").is_file():
                bad(plugin / AGENTS_DIR / f"{name}.md", f"agent definition `{name}` is missing; reinstall the anvil plugin")


def _vendored(root, bad):
    """Compare the Lock file (ADR 0008) with the skill folders; a project with no lock file is not checked.

    shortcut: a folder with no entry counts as an unrecorded vendored skill only when its SKILL.md lacks
    the capability-map link every Anvil-written skill carries; fix here if Anvil's own skills drop it.
    """
    lock_path, skills = root / LOCKFILE.LOCK_NAME, root / "skills"
    if not lock_path.is_file():
        return
    try:
        entries = LOCKFILE.load(lock_path).get("skills", {})
    except (ValueError, AttributeError, OSError):
        entries = None
    if not isinstance(entries, dict) or not all(isinstance(e, dict) for e in entries.values()):
        bad(lock_path, 'cannot be read: it must be a JSON object whose "skills" is an object of skill entries')
        return
    for name, entry in sorted(entries.items()):
        folder = skills / name
        if not folder.is_dir():
            bad(lock_path, f"skill `{name}` is in the lock file but has no folder under skills/; "
                           "restore the folder, or remove the entry if the skill was dropped on purpose")
        elif entry.get("owner") == "upstream" and LOCKFILE.hash_folder(folder) != entry.get("hash"):
            bad(folder, f"skill `{name}` is marked upstream-owned but no longer matches its recorded hash; "
                        f"if the edit is intended, mark it Anvil-owned in {LOCKFILE.LOCK_NAME}")
    for skill_md in sorted(skills.glob("*/SKILL.md")):
        name = skill_md.parent.name
        if name not in entries and CAPABILITY_MAP not in skill_md.read_text():
            bad(skill_md.parent, f"skill `{name}` has a folder but no entry in {LOCKFILE.LOCK_NAME} and no "
                                 f"capability map link; if Anvil wrote it, add the link to its SKILL.md; "
                                 f"if it is vendored, the maintainer records it in the lock")


def _names(root, roots, scope, who, layout_path, bad, notes):
    def in_library(folder, name):
        return any((r / folder / f"{name}.md").is_file() for r in roots)

    for e in scope.get("standards") or []:
        lang, src = e.get("language"), e.get("source", "preset")
        if src != "preset" and not (root / src).is_file():
            bad(layout_path, f"{who}standards source `{src}` does not exist")
        if not in_library("languages", lang) and "extensions" not in e:
            bad(layout_path, f"{who}language `{lang}` has no preset and no `extensions`")
    for d in scope.get("design") or []:
        if "/" in d or d.endswith(".md"):
            if not (root / d).is_file():
                bad(layout_path, f"{who}design file `{d}` does not exist")
        elif not in_library("design", d):
            bad(layout_path, f"{who}design profile `{d}` is neither shipped nor in the Library")
    for g in scope.get("guidelines") or []:
        if not in_library("guidelines", g):
            notes.append(f"{who}guideline `{g}` is not on this machine; it is skipped")


def sections(text):
    """`##` and `###` sections of a Markdown file -> {heading: body}."""
    out, key, buf = {}, None, []
    for line in text.splitlines():
        if re.match(r"#{2,3} ", line):
            if key:
                out[key] = "\n".join(buf).strip()
            key, buf = line.strip(), []
        elif key:
            buf.append(line.rstrip())
    if key:
        out[key] = "\n".join(buf).strip()
    return out


def _adapters(root, bad, notes):
    """Compare the project's copies with the adapters anvil ships (setup-project's re-run reads this)."""
    tracker_file = root / "docs/agents/issue-tracker.md"
    if not tracker_file.is_file():
        return
    m = re.search(r"^# Tracker adapter: (.+)$", tracker_file.read_text(), re.M)
    if not m:
        notes.append("issue-tracker.md names no tracker (`# Tracker adapter: <name>`); adapter copy not compared")
        return
    name = m.group(1).strip()
    if name.lower() == "other":
        return
    trackers = HERE.parent.parent / "setup-project/trackers"
    for copy, shipped in ((tracker_file, trackers / f"{name.lower()}.md"),
                          (root / "docs/agents/work-tracking.md", trackers / f"{name.lower()}.work-tracking.md")):
        if not copy.is_file():
            continue
        if not shipped.is_file():
            notes.append(f"anvil ships no adapter for `{name}`; {copy.name} not compared")
            continue
        have, want = sections(copy.read_text()), sections(shipped.read_text())
        missing = [h for h in want if h not in have]
        differs = [h for h in want if h in have and have[h] != want[h]]
        if missing or differs:
            bad(copy, "stale adapter copy; " + "; ".join(
                f"{label}: {', '.join(h.lstrip('# ') for h in hs)}" for label, hs in (("missing", missing), ("differs", differs)) if hs)
                + "; /anvil:setup-project refreshes it")


def _maps(root, topology, fm, contexts, bad):
    need_map = topology in ("monorepo", "multi-repo")
    map_path, ws_path = root / "GLOSSARY-MAP.md", root / ".agents/workspace.yaml"
    if need_map and not map_path.is_file():
        bad(map_path, f"missing; {topology} needs it")
    if topology == "multi-repo" and not ws_path.is_file():
        bad(ws_path, "missing; multi-repo needs it")
    wanted = {c.get("name"): c for c in contexts}
    if ws_path.is_file():
        ws = {r["name"]: r for v in parse(ws_path.read_text().splitlines()).values()
              if isinstance(v, list) for r in v if isinstance(r, dict) and "name" in r}
        for name in sorted(wanted.keys() - ws.keys()):
            bad(ws_path, f"context `{name}` is in layout.md but not here")
        for name in sorted(ws.keys() - wanted.keys()):
            bad(ws_path, f"`{name}` is here but not in layout.md")
        for name in wanted.keys() & ws.keys():
            if "path" in ws[name] and norm(ws[name]["path"]) != norm(wanted[name].get("path")):
                bad(ws_path, f"`{name}` path is `{ws[name]['path']}` here and `{wanted[name].get('path')}` in layout.md")
    if need_map and map_path.is_file():
        entries = map_entries(map_path.read_text())
        for name in sorted(wanted.keys() - entries.keys()):
            bad(map_path, f"context `{name}` is in layout.md but not here")
        for name in sorted(entries.keys() - wanted.keys()):
            bad(map_path, f"`{name}` is here but not in layout.md")
        for name in wanted.keys() & entries.keys():
            c = wanted[name]
            base = c.get("path", ".")
            for label, got, key, default in (("glossary", entries[name][0], "glossary", "GLOSSARY.md"),
                                             ("ADR folder", entries[name][1], "adr", "docs/adr/")):
                want = norm(posixpath.join(norm(base), c.get(key) or fm.get(key) or default))
                if got and got != want:
                    bad(map_path, f"`{name}` {label} is `{got}` here and `{want}` in layout.md")


def board_members():
    """Paths of the Board's member repositories, or None when `orbit` cannot say."""
    try:
        out = subprocess.run(["orbit", "repo", "list", "--json"], capture_output=True, text=True, timeout=30)
        return [r["path"] for r in json.loads(out.stdout)["data"]["repositories"]]
    except (OSError, ValueError, KeyError, subprocess.SubprocessError):
        return None


def check_machine(shipped, library):
    return RESOLVE.check_machine(shipped, library)


def main(argv=None):
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("--root", default=".", help="folder holding docs/agents/")
    a.add_argument("--scope", choices=("project", "machine", "all"), default="all")
    a.add_argument("--harness", choices=HARNESSES, help="the harness running this check; agent definitions are checked on claude")
    a.add_argument("--library", help="default: $ANVIL_HOME/library or ~/.anvil/library")
    a.add_argument("--shipped", default=str(HERE.parent.parent / "config/library"))
    n = a.parse_args(argv)
    lib = Path(n.library) if n.library else RESOLVE.root() / "library"
    root = Path(n.root).resolve()
    problems, notes = [], []
    if n.scope in ("project", "all"):
        board = board_members() if (root / "docs/agents/work-tracking.md").is_file() else None
        if board is None and (root / "docs/agents/work-tracking.md").is_file():
            notes.append("could not read the Board's members (`orbit repo list --json`); membership not checked")
        p, t = check_project(root, n.shipped, lib if lib.is_dir() else None, board, harness=n.harness)
        problems += p
        notes += t
    if n.scope in ("machine", "all"):
        p, t = check_machine(n.shipped, lib)
        problems += p
        notes += t
    for note in notes:
        print(f"note: {note}")
    for path, line, msg in problems:
        try:
            path = Path(path).relative_to(root)
        except ValueError:
            pass
        print(f"{path}:{line}: {msg}" if line else f"{path}: {msg}")
    print(f"doctor: {len(problems)} problem(s), {len(notes)} note(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
