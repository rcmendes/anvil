#!/usr/bin/env python3
"""Gate script: run a repo's verify command and record one JSON result. Standard library only.

Writes `<out>/<ticket>.json` (default out: `<repo>/.scratch/gate`) with verdict, exit_code, log, reason, fingerprint (sha256 of HEAD plus the tracked diff, the work identity of the attempts),
and prints it. Exit status is 0 only when the verdict is passed. The verify command comes from
`--verify`, else the top-level `verify:` of `<repo>/docs/agents/layout.md`.

Attempts: the first run of a ticket is the build; each later run on changed work is a fix round (state in
`<out>/<ticket>.state.json`). Re-running on unchanged work uses no attempt. After `max_attempts` fix rounds
(layout.md, default 3) still failing, or when two fix rounds in a row fail the same checks, the verdict is
`blocked` with an `escalation`. A failing check is a log line starting FAIL, ERROR, FAILED, "not ok" or "--- FAIL".
Tamper: a diff against `--base` that changes the gate script (when it lives in the repo), the `verify:` entry of layout.md, or the file layout.md names under `test_config:` gives verdict `blocked` with escalation `tamper`, even if verify passes; a layout.md not tracked at base gives status `not_run` on the first run, which records layout `verify` and `test_config` in `<out>/<ticket>.pins.json`; every later run compares against them and a change is tamper, as is a `--verify` that differs from the first run's (tracked layout or not). A multi-line `verify:` or `test_config:` value fails the check (only single-line values are compared).
Time limit: `verify_timeout_minutes` in layout.md (default 30; a missing, non-numeric or non-positive value gives 30). A verify past it is killed with its children and the verdict is `blocked` with a timeout `reason` and no `escalation`: verify could not run, which is not a fourth escalation.
Integration branch: `--ticket-files NAME=path[,path...]` (repeat per ticket; paths are repo-relative files, or folders ending in `/`) makes a failed run attribute its failing checks. A ticket is implicated when one of its paths (or, for a .py file, its dotted module name) appears in a failing check's own output: the FAIL line and what follows it up to the next ==== rule, "Ran" line or passing line (ok, PASS). The dotted name counts only inside a unittest id `(mod.Case)` or after `import`/`from`, so prose such as "invalid config" matches nothing. Absolute paths under the repo and a leading `./` are read as repo-relative; `a.py` and `a.pyc` are different files. A path owned by two tickets is refused. Exactly one ticket gives `integration: {status: attributed, tickets: [name]}` and verdict `failed`; several or none gives `integration.status: escalation` and verdict `blocked` with escalation event `unattributed`; an `attempt_cap`, `no_progress` or `tamper` escalation already set wins and is kept, and the attribution still shows under `integration`. When verify did not fail on its own checks (it could not run, or only the test-set or tamper checks failed) the status is `not_run` and the verdict is unchanged. Without `--ticket-files`, `integration` is null.
Test set: all python test files (test_*.py, *_test.py) are counted at `--base` and now (tests, skip markers incl. xfail), so a move or rename nets zero; fewer tests (unless
`--removes-tests`) or more skips fail the gate, reported under `test_set`. A changed test file of another language, or any code file under tests/ or test/ that is not a python test, gives status `not_run`; an unresolvable `--base` in a git repo fails the gate.
shortcut: the inventory is a regex over source text, not the test runner's own listing; upgrade when a language needs it.
shortcut: work identity is HEAD plus the tracked diff, so untracked-only edits look unchanged; upgrade if fix rounds add untracked files without committing.
shortcut: a monorepo or multi-repo layout keeps verify per context, so pass --verify there; read it from the layout when that is needed.
"""
import argparse
import hashlib
import json
import os
import re
import signal
import subprocess
import sys
from pathlib import Path


LAYOUT = "docs/agents/layout.md"


def front_value(text, key):
    m = re.search(rf"^{key}:[ \t]*(.+?)[ \t]*$", text.split("\n---", 1)[0], re.M)
    return m.group(1) if m else None


def layout_value(repo, key):
    try:
        return front_value((repo / LAYOUT).read_text(), key)
    except OSError:
        return None


def fingerprint(repo):
    git = lambda *a: subprocess.run(["git", "-C", str(repo), *a], capture_output=True, text=True).stdout
    return git("rev-parse", "HEAD") + git("diff", "HEAD")


FAIL_LINE = re.compile(r"^(FAIL|ERROR|FAILED|not ok|--- FAIL)\b")


def failing_checks(log, code):
    lines = Path(log).read_text(errors="replace").splitlines()
    found = [l.strip() for l in lines if FAIL_LINE.match(l)]
    # no check line: the log tail tells two different failures with the same exit code apart
    return found or [f"exit {code}: " + " | ".join(l.strip() for l in lines if l.strip())[-300:]]


END_LINE = re.compile(r"^(====|Ran |ok\b|PASS\b|--- PASS)")


def failure_text(log, repo):
    """The output of the failing checks only, with paths made repo-relative: each failing line and what follows it, up to the next ==== rule, "Ran" line or passing line."""
    keep, inside = [], False
    for l in Path(log).read_text(errors="replace").splitlines():
        if FAIL_LINE.match(l):
            inside = True
        elif END_LINE.match(l):
            inside = False
        if inside:
            keep.append(l)
    return re.sub(r"(?<![\w.])\./", "", "\n".join(keep).replace(f"{repo}/", ""))


def touches(text, path):
    end = "" if path.endswith("/") else r"(?!\w)"
    if re.search(r"(?<![\w./-])" + re.escape(path) + end, text):
        return True
    dotted = re.escape(path[:-3].replace("/", "."))  # a module name counts only as a unittest id or an import
    return path.endswith(".py") and bool(re.search(rf"(?:\(|\bimport |\bfrom ){dotted}(?!\w)", text))


def attribute(log, owners, repo):
    """Name the ticket whose files the failing checks touch; several tickets or none is an escalation."""
    text = failure_text(log, repo)
    hit = sorted(t for t, paths in owners.items() if any(touches(text, p) for p in paths))
    if len(hit) == 1:
        return {"status": "attributed", "tickets": hit, "detail": f"the failing checks touch files of {hit[0]} only"}
    detail = f"the failing checks touch files of several tickets: {', '.join(hit)}" if hit else "the failing checks touch no ticket's files"
    return {"status": "escalation", "tickets": hit, "detail": detail}


def parse_owners(specs):
    """NAME=path[,path...] per ticket; a malformed, duplicate or out-of-repo entry is an error, not a skipped ticket."""
    owners = {}
    for spec in specs:
        name, _, rest = spec.partition("=")
        name, paths = name.strip(), [x.strip() for x in rest.split(",") if x.strip()]
        if not name or not paths or name in owners:
            raise ValueError(f"--ticket-files {spec!r}: expected NAME=path[,path...] with a new name and at least one path")
        if any(Path(x).is_absolute() or ".." in Path(x).parts for x in paths):
            raise ValueError(f"--ticket-files {spec!r}: paths must be inside the repo")
        paths = [re.sub(r"^(\./)+", "", x) for x in paths]
        if any(x in other for other in owners.values() for x in paths):
            raise ValueError(f"--ticket-files {spec!r}: a path is already owned by another ticket")
        owners[name] = paths
    return owners


PY_TEST = re.compile(r"(test_[^/]*|[^/]*_test)\.py")
OTHER_TEST = re.compile(r"[^/]*(\.test\.|\.spec\.|_test\.|^test_)[^/]*|.*/__tests__/.*")
TEST_DIR_CODE = re.compile(r"(.*/)?tests?/.*\.(py|js|jsx|ts|tsx|go|rb|java|rs|sh)")
SKIP = re.compile(r"@(?:unittest|pytest\.mark)\.(?:skip\w*|xfail)|\bskipTest\(|\bpytest\.skip\(")


def inventory(text):
    return len(re.findall(r"^\s*(?:async\s+)?def test\w*", text, re.M)), len(SKIP.findall(text))


def test_set(repo, base, removes_tests):
    """Compare the whole python test inventory at base and now (a move or rename nets zero); other languages are reported, not checked."""
    git = lambda *a: subprocess.run(["git", "-C", str(repo), *a], capture_output=True, text=True)
    if git("rev-parse", "--is-inside-work-tree").returncode:
        return {"status": "not_run", "findings": ["not a git repository: no base to compare"]}
    if git("rev-parse", "--verify", "-q", f"{base}^{{commit}}").returncode:
        return {"status": "failed", "findings": [f"base {base} did not resolve, so the test set cannot be compared"]}
    changed = git("diff", "--name-only", base).stdout.split() + git("ls-files", "--others", "--exclude-standard").stdout.split()
    unread = sorted({n for n in changed if not PY_TEST.fullmatch(Path(n).name) and (OTHER_TEST.fullmatch(n) or TEST_DIR_CODE.fullmatch(n))})
    before, now = [0, 0], [0, 0]
    for n in git("ls-tree", "-r", "--name-only", base).stdout.split():
        if PY_TEST.fullmatch(Path(n).name):
            inv = inventory(git("show", f"{base}:{n}").stdout)
            before[:] = [before[0] + inv[0], before[1] + inv[1]]
    for n in git("ls-files", "-co", "--exclude-standard").stdout.split():
        if PY_TEST.fullmatch(Path(n).name) and (repo / n).is_file():
            inv = inventory((repo / n).read_text(errors="replace"))
            now[:] = [now[0] + inv[0], now[1] + inv[1]]
    findings = []
    if now[0] < before[0] and not removes_tests:
        findings.append(f"tests removed: {before[0]} at base, {now[0]} now")
    if now[1] > before[1]:
        findings.append(f"skip markers added: {before[1]} at base, {now[1]} now")
    if findings:
        return {"status": "failed", "findings": findings}
    if unread:
        return {"status": "not_run", "findings": [f"cannot read the test inventory of: {', '.join(unread)}"]}
    return {"status": "passed", "findings": []}


def multiline(text, key):
    """True when the key's value runs onto indented continuation lines, which front_value does not read."""
    return bool(re.search(rf"^{key}:[^\n]*\n[ \t]+\S", text.split("\n---", 1)[0], re.M))


def tamper(repo, base, pins=None, now_pins=None):
    """Fail when the diff against base changes the gate script, the layout's verify entry or its test_config file,
    or when verify or test_config differ from what the first gate run recorded (pins)."""
    pins, now_pins = pins or {}, now_pins or {}
    git = lambda *a: subprocess.run(["git", "-C", str(repo), *a], capture_output=True, text=True)
    if git("rev-parse", "--verify", "-q", f"{base}^{{commit}}").returncode:
        return {"status": "not_run", "findings": [f"base {base} did not resolve, so tamper cannot be checked"]}
    was = git("show", f"{base}:{LAYOUT}")
    now = (repo / LAYOUT).read_text() if (repo / LAYOUT).exists() else ""
    findings, paths = [], []
    untracked = was.returncode and (repo / LAYOUT).exists()
    for key in ("verify", "test_config"):
        if multiline(was.stdout, key) or multiline(now, key):
            findings.append(f"{key} entry in {LAYOUT} is multi-line; the gate compares one line only")
        elif not untracked and front_value(was.stdout, key) != front_value(now, key):
            findings.append(f"{key} entry in {LAYOUT} changed")
        elif untracked and key in pins and pins[key] != now_pins.get(key):
            findings.append(f"{key} changed since the first gate run")
    if pins and pins.get("verify_flag") != now_pins.get("verify_flag"):
        findings.append("--verify changed since the first gate run")
    if untracked:  # no base copy: the recorded pins are the only fingerprint
        if not pins:
            return {"status": "not_run", "findings": [f"{LAYOUT} is not tracked at base, so verify and test_config have no fingerprint yet; recorded for the next run"]}
        return {"status": "failed" if findings else "passed", "findings": findings}
    before = was.stdout
    config = front_value(before, "test_config")
    if config and (Path(config).is_absolute() or ".." in Path(config).parts):
        findings.append(f"test_config {config} is not a path inside the repo")
    elif config:
        paths.append(config)
    try:
        paths.append(str(Path(__file__).resolve().relative_to(repo)))
    except ValueError:
        pass  # shortcut: a gate script outside the repo cannot be changed by its diff; upgrade if it ships elsewhere in the diff
    for n in paths:
        old, new = git("show", f"{base}:{n}"), repo / n
        if old.returncode != (not new.is_file()) or (new.is_file() and old.stdout != new.read_text(errors="replace")):
            findings.append(f"{n} changed")
    return {"status": "failed" if findings else "passed", "findings": findings}


DEFAULT_ATTEMPTS, DEFAULT_MINUTES = 3, 30


def parse_attempts(raw):
    """`max_attempts`: an integer of 1 or more, else None (the caller uses DEFAULT_ATTEMPTS)."""
    return int(raw) if raw.isdigit() and int(raw) >= 1 else None


def parse_minutes(raw):
    """`verify_timeout_minutes`: a positive finite number, else None (the caller uses DEFAULT_MINUTES)."""
    try:
        v = float(raw)
    except ValueError:
        return None
    return v if 0 < v < float("inf") else None


def limit_minutes(repo):
    """The verify time limit from layout.md `verify_timeout_minutes`; a missing or invalid value gives the default."""
    return parse_minutes(layout_value(repo, "verify_timeout_minutes") or "") or DEFAULT_MINUTES


def run(repo, verify, log, minutes=30):
    """Return (exit_code, reason, timed_out); reason is None unless the command could not run to the end."""
    if not verify:
        return None, "no verify command: pass --verify or set verify in docs/agents/layout.md", False
    with open(log, "wb") as out:
        try:
            # own session, so a timeout can kill the whole process group, children included
            proc = subprocess.Popen(verify, shell=True, cwd=repo, stdout=out, stderr=subprocess.STDOUT, start_new_session=True)
        except OSError as e:
            return None, f"verify command could not start: {e}", False
        try:
            code = proc.wait(timeout=minutes * 60)
        except subprocess.TimeoutExpired:
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass  # the group is already gone
            proc.wait()
            return None, f"verify timed out after {minutes:g} minute(s) and was killed; it cannot run within the limit", True
    if code in (126, 127):  # the shell's "not executable" and "not found"
        return code, f"verify command could not start (shell exit {code}); see log", False
    return code, None, False


def integration_result(owners, ok, code, reason, log, repo):
    """passed, not_run (verify did not fail on its own checks) or the attribution of the failing checks."""
    if ok:
        return {"status": "passed", "tickets": [], "detail": ""}
    if code in (None, 0) or reason:
        return {"status": "not_run", "tickets": [], "detail": "verify did not fail on its own checks, so the failure cannot be attributed"}
    return attribute(log, owners, repo)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repo", required=True)
    p.add_argument("--ticket", required=True, help="ticket key, or the integration branch name")
    p.add_argument("--base", required=True)
    p.add_argument("--verify")
    p.add_argument("--out")
    p.add_argument("--removes-tests", action="store_true", help="the ticket removes tests on purpose")
    p.add_argument("--ticket-files", action="append", default=[], metavar="NAME=PATHS", help="a ticket's files, to attribute a failed integration branch (repeatable)")
    a = p.parse_args(argv)
    try:
        owners = parse_owners(a.ticket_files)
    except ValueError as e:
        p.error(str(e))
    repo = Path(a.repo).resolve()
    out = Path(a.out) if a.out else repo / ".scratch" / "gate"
    out.mkdir(parents=True, exist_ok=True)
    name = re.sub(r"[^\w.-]", "_", a.ticket)
    log = out / f"{name}.log"
    verify = a.verify or layout_value(repo, "verify")
    minutes = limit_minutes(repo)
    code, reason, timed_out = run(repo, verify, log, minutes)
    cap = parse_attempts(layout_value(repo, "max_attempts") or "") or DEFAULT_ATTEMPTS
    state_file = out / f"{name}.state.json"
    rounds = json.loads(state_file.read_text()) if state_file.exists() else []
    fp = fingerprint(repo)
    ts = test_set(repo, a.base, a.removes_tests)
    pins_file = out / f"{name}.pins.json"  # first-run record of verify and test_config; outlives a pass
    now_pins = {"verify": layout_value(repo, "verify"), "test_config": layout_value(repo, "test_config"), "verify_flag": a.verify}
    pins = json.loads(pins_file.read_text()) if pins_file.exists() else {}
    tp = tamper(repo, a.base, pins, now_pins)
    if not pins:
        pins_file.write_text(json.dumps(now_pins))
    ok = code == 0 and ts["status"] != "failed" and tp["status"] != "failed"
    failures = ([] if code == 0 else failing_checks(log, code)) + [f"test-set: {f}" for f in ts["findings"] if ts["status"] == "failed"]
    failures += [f"tamper: {f}" for f in tp["findings"] if tp["status"] == "failed"]
    this = {"fingerprint": fp, "failures": failures}
    if timed_out:
        pass  # verify could not run: not an attempt, so the state stays as it was
    elif rounds and rounds[-1]["fingerprint"] == fp:
        rounds[-1] = this  # unchanged work: not a new round
        state_file.write_text(json.dumps(rounds))
    else:
        rounds.append(this)
        state_file.write_text(json.dumps(rounds))
    if ok:
        state_file.unlink(missing_ok=True)  # a pass ends the ticket's attempt history
    fixes = [r["failures"] for r in rounds[1:]]
    verdict, escalation = ("passed" if ok else "failed"), None
    if tp["status"] == "failed":
        verdict, escalation = "blocked", {"event": "tamper", "detail": "; ".join(tp["findings"])}
    elif timed_out:  # verify cannot run: blocked, but not an escalation event
        verdict = "blocked"
    elif not ok and len(fixes) >= cap:
        verdict, escalation = "blocked", {"event": "attempt_cap", "detail": f"still failing after {cap} fix round(s)"}
    elif not ok and len(fixes) >= 2 and fixes[-1] == fixes[-2]:
        verdict, escalation = "blocked", {"event": "no_progress", "detail": "two fix rounds in a row failed the same checks"}
    integration = integration_result(owners, ok, code, reason, log, repo) if owners else None
    if integration and integration["status"] == "escalation" and escalation is None:
        verdict, escalation = "blocked", {"event": "unattributed", "detail": integration["detail"]}
    result = {
        "ticket": a.ticket, "base": a.base, "fingerprint": hashlib.sha256(fp.encode()).hexdigest(), "verdict": verdict,
        "exit_code": code, "test_set": ts, "tamper": tp, "log": str(log), "reason": reason,
        "verify_timeout_minutes": minutes, "attempts": len(fixes), "max_attempts": cap, "round_failures": fixes[-2:] if escalation else fixes[-1:],
        "escalation": escalation, "integration": integration,
    }
    text = json.dumps(result, indent=2)
    (out / f"{name}.json").write_text(text + "\n")
    print(text)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
