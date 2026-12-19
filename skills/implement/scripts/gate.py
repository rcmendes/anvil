#!/usr/bin/env python3
"""Gate script: run a repo's verify command and record one JSON result. Standard library only.

Writes `<out>/<ticket>.json` (default out: `<repo>/.scratch/gate`) with verdict, exit_code, log, reason,
and prints it. Exit status is 0 only when the verdict is passed. The verify command comes from
`--verify`, else the top-level `verify:` of `<repo>/docs/agents/layout.md`.

Attempts: the first run of a ticket is the build; each later run on changed work is a fix round (state in
`<out>/<ticket>.state.json`). Re-running on unchanged work uses no attempt. After `max_attempts` fix rounds
(layout.md, default 3) still failing, or when two fix rounds in a row fail the same checks, the verdict is
`blocked` with an `escalation`. A failing check is a log line starting FAIL, ERROR, FAILED, "not ok" or "--- FAIL".
shortcut: work identity is HEAD plus the tracked diff, so untracked-only edits look unchanged; upgrade if fix rounds add untracked files without committing.
shortcut: a monorepo or multi-repo layout keeps verify per context, so pass --verify there; read it from the layout when that is needed.
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path


def layout_value(repo, key):
    try:
        text = (repo / "docs/agents/layout.md").read_text()
    except OSError:
        return None
    m = re.search(rf"^{key}:[ \t]*(.+?)[ \t]*$", text.split("\n---", 1)[0], re.M)
    return m.group(1) if m else None


def fingerprint(repo):
    git = lambda *a: subprocess.run(["git", "-C", str(repo), *a], capture_output=True, text=True).stdout
    return git("rev-parse", "HEAD") + git("diff", "HEAD")


def failing_checks(log, code):
    pat = re.compile(r"^(FAIL|ERROR|FAILED|not ok|--- FAIL)\b")
    lines = Path(log).read_text(errors="replace").splitlines()
    found = [l.strip() for l in lines if pat.match(l)]
    # no check line: the log tail tells two different failures with the same exit code apart
    return found or [f"exit {code}: " + " | ".join(l.strip() for l in lines if l.strip())[-300:]]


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
    code, reason = run(repo, a.verify or layout_value(repo, "verify"), log)
    cap = layout_value(repo, "max_attempts") or ""
    cap = int(cap) if cap.isdigit() and int(cap) >= 1 else 3  # invalid values fall back to the default
    state_file = out / f"{name}.state.json"
    rounds = json.loads(state_file.read_text()) if state_file.exists() else []
    fp = fingerprint(repo)
    this = {"fingerprint": fp, "failures": [] if code == 0 else failing_checks(log, code)}
    if rounds and rounds[-1]["fingerprint"] == fp:
        rounds[-1] = this  # unchanged work: not a new round
    else:
        rounds.append(this)
    if code == 0:
        state_file.unlink(missing_ok=True)  # a pass ends the ticket's attempt history
    else:
        state_file.write_text(json.dumps(rounds))
    fixes = [r["failures"] for r in rounds[1:]]
    verdict, escalation = ("passed" if code == 0 else "failed"), None
    if code != 0 and len(fixes) >= cap:
        verdict, escalation = "blocked", {"event": "attempt_cap", "detail": f"still failing after {cap} fix round(s)"}
    elif code != 0 and len(fixes) >= 2 and fixes[-1] == fixes[-2]:
        verdict, escalation = "blocked", {"event": "no_progress", "detail": "two fix rounds in a row failed the same checks"}
    result = {
        "ticket": a.ticket, "base": a.base, "verdict": verdict,
        "exit_code": code, "log": str(log), "reason": reason,
        "attempts": len(fixes), "max_attempts": cap, "round_failures": fixes[-2:] if escalation else fixes[-1:],
        "escalation": escalation,
    }
    text = json.dumps(result, indent=2)
    (out / f"{name}.json").write_text(text + "\n")
    print(text)
    return 0 if code == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
