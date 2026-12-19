#!/usr/bin/env python3
"""Gate script: run a repo's verify command and record one JSON result. Standard library only.

Writes `<out>/<ticket>.json` (default out: `<repo>/.scratch/gate`) with verdict, exit_code, log, reason,
and prints it. Exit status is 0 only when the verdict is passed. The verify command comes from
`--verify`, else the top-level `verify:` of `<repo>/docs/agents/layout.md`.
shortcut: a monorepo or multi-repo layout keeps verify per context, so pass --verify there; read it from the layout when that is needed.
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path


def layout_verify(repo):
    try:
        text = (repo / "docs/agents/layout.md").read_text()
    except OSError:
        return None
    m = re.search(r"^verify:[ \t]*(.+?)[ \t]*$", text.split("\n---", 1)[0], re.M)
    return m.group(1) if m else None


def run(repo, verify, log):
    """Return (exit_code, reason); reason is None unless the command could not start."""
    if not verify:
        return None, "no verify command: pass --verify or set verify in docs/agents/layout.md"
    with open(log, "wb") as out:
        try:
            code = subprocess.run(verify, shell=True, cwd=repo, stdout=out, stderr=subprocess.STDOUT).returncode
        except OSError as e:
            return None, f"verify command could not start: {e}"
    if code in (126, 127):  # the shell's "not executable" and "not found"
        return code, f"verify command could not start (shell exit {code}); see log"
    return code, None


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repo", required=True)
    p.add_argument("--ticket", required=True, help="ticket key, or the integration branch name")
    p.add_argument("--base", required=True)
    p.add_argument("--verify")
    p.add_argument("--out")
    a = p.parse_args(argv)
    repo = Path(a.repo).resolve()
    out = Path(a.out) if a.out else repo / ".scratch" / "gate"
    out.mkdir(parents=True, exist_ok=True)
    name = re.sub(r"[^\w.-]", "_", a.ticket)
    log = out / f"{name}.log"
    code, reason = run(repo, a.verify or layout_verify(repo), log)
    result = {
        "ticket": a.ticket, "base": a.base,
        "verdict": "passed" if code == 0 else "failed",
        "exit_code": code, "log": str(log), "reason": reason,
    }
    text = json.dumps(result, indent=2)
    (out / f"{name}.json").write_text(text + "\n")
    print(text)
    return 0 if code == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
