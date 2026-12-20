#!/usr/bin/env python3
"""Claude Code Stop hook: a backstop that runs the gate script when a dispatched run tries to finish. Standard library only.

Claude Code sends the Stop input as JSON on stdin. The hook exits:
- 0 when `stop_hook_active` is true (Claude is already continuing because of an earlier block; the cap of 8 consecutive blocks is Claude's, and the attempt cap is the gate script's, not this hook's);
- 0 when the repo has no dispatch file, so a developer just talking to Claude is never gated;
- 0 when the gate passes, or when it returns verdict `blocked` (an escalation the dispatcher reads from the gate's result file; continuing cannot fix it);
- 2 with the reason on stderr when the gate fails, or when the gate could not run (a bad dispatch file, no gate result), since a guard that could not run must never look like a pass;
- 1 with a message on stderr when the hook input is unreadable.

A dispatched run is marked by `<repo>/.scratch/dispatch.json`, written by the dispatcher before the implementer starts and removed when
the run ends: {"ticket": "<key>", "base": "<ref>", "removes_tests": false, "verify": "<command>"}; `verify` is optional, the brief's verify command, and the hook passes it as `--verify`. `<repo>` is the git top level of the session's `cwd`.
The gate script writes its result file; this hook only calls it.
"""
import json
import subprocess
import sys
from pathlib import Path

GATE = Path(__file__).resolve().parent / "gate.py"


def fail(msg, code=2):
    print(msg, file=sys.stderr)
    return code


def main(stdin=sys.stdin):
    try:
        event = json.load(stdin)
        cwd = Path(event["cwd"])
        active = event.get("stop_hook_active", False)
    except (ValueError, KeyError, TypeError, OSError) as e:
        return fail(f"anvil stop hook: unreadable hook input ({e!r}); the gate did not run", 1)
    if active is True:
        return 0
    try:
        top = subprocess.run(["git", "-C", str(cwd), "rev-parse", "--show-toplevel"], capture_output=True, text=True)
    except OSError as e:
        return fail(f"anvil stop hook: git could not run ({e!r}); treating this as not a dispatched run", 0)
    repo = Path(top.stdout.strip()) if top.returncode == 0 else cwd
    marker = repo / ".scratch" / "dispatch.json"
    if not marker.exists():
        return 0
    try:
        dispatch = json.loads(marker.read_text())
        ticket, base = dispatch["ticket"], dispatch["base"]
        if not (isinstance(ticket, str) and ticket and isinstance(base, str) and base):
            raise ValueError("ticket and base must be non-empty strings")
        if not isinstance(dispatch.get("removes_tests", False), bool):
            raise ValueError("removes_tests must be true or false")
        verify = dispatch.get("verify")
        if verify is not None and not (isinstance(verify, str) and verify):
            raise ValueError("verify must be a non-empty string")
    except (ValueError, KeyError, TypeError, OSError) as e:
        return fail(f"anvil stop hook: {marker} is unreadable ({e!r}); the gate did not run. Fix or remove the dispatch file.")
    cmd = [sys.executable, str(GATE), "--repo", str(repo), "--ticket", ticket, "--base", base]
    if dispatch.get("removes_tests"):
        cmd.append("--removes-tests")
    if verify:
        cmd += ["--verify", verify]  # the implementer's gate runs pass it too; gate.py treats a changed --verify as tamper
    run = subprocess.run(cmd, capture_output=True, text=True)
    if run.returncode == 0:
        return 0
    try:
        result = json.loads(run.stdout)
        if not isinstance(result, dict):
            raise ValueError("gate output is not an object")
    except ValueError:
        last = (run.stderr.strip().splitlines() or ["no output"])[-1]  # the last line of a traceback names the error
        return fail(f"anvil stop hook: the gate did not run (exit {run.returncode}): {last}")
    if result.get("verdict") == "blocked":
        print(f"anvil stop hook: gate blocked for {ticket}: {result.get('escalation')}; not continuing", file=sys.stderr)
        return 0
    try:  # the result's round_failures is empty on the build round, so quote the verify log
        tail = Path(result["log"]).read_text(errors="replace")[-1000:]
    except (KeyError, TypeError, OSError):
        tail = f"(verify log {result.get('log')} unreadable)"
    return fail(f"The gate failed for {ticket} (verdict {result.get('verdict')}, exit {result.get('exit_code')}, "
                f"tamper {(result.get('tamper') or {}).get('findings')}, test set {(result.get('test_set') or {}).get('findings')}). "
                f"Fix it, then stop again. End of the verify log:\n{tail}")


if __name__ == "__main__":
    sys.exit(main())
