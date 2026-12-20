"""Deterministic graders for what the skills produce. Each returns a list of failure strings (empty = pass)."""
import functools
import hashlib
import json
import os
import re
import subprocess
import tempfile
import urllib.parse
from pathlib import Path

import fixture

SPEC_SECTIONS = ["Problem Statement", "Solution", "User Stories", "Implementation Decisions",
                 "Testing Decisions", "Threat Model", "Non-functional Requirements",
                 "Acceptance Criteria", "Out of Scope", "Further Notes"]
EDGE_TYPES = {"merge", "snapshot", "release"}
GLOSSARY_TERMS = ["Account", "Posting", "Statement view", "Statement"]
ATTRIBUTION = re.compile(r"co-authored-by|generated with|claude", re.I)


def sections(text):
    parts = re.split(r"^## (.+?)\s*$", text, flags=re.M)
    return list(zip(parts[1::2], parts[2::2]))


def stories(text):
    body = dict(sections(text)).get("User Stories", "")
    return re.findall(r"^### (US-\d+) (.+?)\n(.*?)(?=^### |\Z)", body, re.S | re.M)


def unmarked(term, text):
    """True when `term` occurs in `text` outside an *italic* span."""
    plain = re.sub(r"\*[^*\n]+\*", "", re.sub(r"\*\*[^*\n]+\*\*", "", text))
    return re.search(rf"\b{re.escape(term)}\b", plain, re.I) is not None


def grade_spec(text):
    f = []
    heads = [h for h, _ in sections(text)]
    if heads != SPEC_SECTIONS:
        f.append(f"sections {heads} != {SPEC_SECTIONS}")
    body = dict(sections(text))
    for h in ("Threat Model", "Non-functional Requirements", "Acceptance Criteria"):
        if not body.get(h, "").strip():
            f.append(f"empty NEW section: {h}")
    if not re.search(r"^- \[ \] .{10,}", body.get("Acceptance Criteria", ""), re.M):
        f.append("no '- [ ]' acceptance criterion")
    seen = set()
    for line in re.findall(r"^- \[ \] (.*)$", body.get("Acceptance Criteria", ""), re.M):
        m = re.match(r"(US-\d+) (AC-\d+) ", line)
        if not m:
            f.append(f"criterion without 'US-NN AC-NN' ids: {line[:40]!r}")
        elif m.groups() in seen:
            f.append(f"repeated AC id: {' '.join(m.groups())}")
        else:
            seen.add(m.groups())
    us = stories(text)
    for sid in sorted({s for s, _ in seen} - {i for i, _, _ in us}):
        f.append(f"criterion for unknown story {sid}")
    if len(us) < 3:
        f.append(f"expected >=3 stories, got {len(us)}")
    ids = [i for i, _, _ in us]
    if ids != [f"US-{n:02d}" for n in range(1, len(ids) + 1)] or len(set(ids)) != len(ids):
        f.append(f"story ids not unique/sequential from 01: {ids}")
    if re.search(r"^## User Stories\s*\n(?!\s*### )\S", text, re.M):
        f.append("prose before first story in User Stories")
    repos = set()
    for i, title, b in us:
        if re.search(r"status", b, re.I):
            f.append(f"{i}: has a status")
        if "*" in title or "`" in title:
            f.append(f"{i}: title not plain")
        m = re.search(r"^Repo: (api|web)$", b, re.M)
        if not m:
            f.append(f"{i}: missing/invalid Repo line")
        else:
            repos.add(m.group(1))
        if not re.search(r"\*\*As an?\*\*.*\*\*I want\*\*.*\*\*so that\*\*", b, re.S):
            f.append(f"{i}: not in As a / I want / so that form with bold markers")
        for term in GLOSSARY_TERMS:
            if unmarked(term, re.sub(r"^Repo:.*$", "", b, flags=re.M)):
                f.append(f"{i}: glossary term '{term}' not italic")
                break
    if repos != {"api", "web"}:
        f.append(f"stories cover repos {repos}, expected api and web")
    decisions = body.get("Implementation Decisions", "")
    if not ("api" in decisions and "web" in decisions):
        f.append("implementation decisions do not name both repos")
    if re.search(r"\b\w+/\w+\.(py|js|ts)\b", decisions):
        f.append("file path in implementation decisions")
    if "PDF" not in body.get("Out of Scope", "") and "pdf" not in body.get("Out of Scope", "").lower():
        f.append("out-of-scope item from the conversation (PDF) missing")
    return f


def front_matter(text):
    m = re.match(r"---\n(.*?)\n---\n(.*)", text, re.S)
    if not m:
        return None, text
    fm, key = {}, None
    for line in m.group(1).split("\n"):
        k = re.match(r"^(\w+):\s*(.*)$", line)
        if k:
            key = k.group(1)
            fm[key] = k.group(2).split("#")[0].strip()
        elif key:
            fm[key] += "\n" + line
    return fm, m.group(2)


def edges(raw):
    return re.findall(r"id:\s*([\w-]+)\s*,?\s*(?:\n\s*)?type:\s*(\w+)", raw)


def grade_tickets(feature: Path, spec_text):
    f = []
    files = sorted((feature / "issues").glob("*.md"))
    if len(files) < 2:
        return [f"expected >=2 tickets, got {len(files)}"]
    tickets = {}
    for p in files:
        fm, body = front_matter(p.read_text())
        if fm is None:
            f.append(f"{p.name}: no front matter")
            continue
        tickets[fm.get("id", p.stem)] = (fm, body, p)
    story_ids = {i for i, _, _ in stories(spec_text)}
    story_repo = {i: re.search(r"^Repo: (\w+)", b, re.M).group(1) for i, _, b in stories(spec_text)}
    covered = {}
    deps = {}
    for tid, (fm, body, p) in tickets.items():
        if fm.get("id") != p.stem:
            f.append(f"{p.name}: id {fm.get('id')} != file name")
        if fm.get("type") != "ticket":
            f.append(f"{tid}: type != ticket")
        if fm.get("kind") not in ("agent", "human"):
            f.append(f"{tid}: bad kind {fm.get('kind')}")
        if fm.get("kind") == "agent" and fm.get("repo") not in ("api", "web"):
            f.append(f"{tid}: agent ticket repo {fm.get('repo')}")
        if "## What to build" not in body or not re.search(r"^- \[ \] ", body, re.M):
            f.append(f"{tid}: body missing What to build / acceptance checklist")
        parent = fm.get("parent", "").strip()
        if parent and parent not in story_ids:
            f.append(f"{tid}: parent {parent} is not a story")
        if parent in story_repo and fm.get("repo") != story_repo[parent]:
            f.append(f"{tid}: repo {fm.get('repo')} != parent story repo {story_repo[parent]}")
        for s in [parent] + re.findall(r"US-\d+", fm.get("delivers", "")):
            if s:
                covered.setdefault(s, tid)
        deps[tid] = []
        for dep, typ in edges(fm.get("blocked_by", "")):
            deps[tid].append(dep)
            if typ not in EDGE_TYPES:
                f.append(f"{tid}: edge type {typ}")
            if dep not in tickets:
                f.append(f"{tid}: blocked_by unknown id {dep}")
            if typ in ("snapshot", "release") and not re.search(r"snapshot|release|pre-release|published", body, re.I):
                f.append(f"{tid}: {typ} edge without a reason in the body")
        if re.search(r"\b(report|summary)\b", body, re.I) and "Statement" in body:
            f.append(f"{tid}: uses an avoided alias for Statement")
    for s in sorted(story_ids - set(covered)):
        f.append(f"story {s} covered by no ticket")
    delivered = {c for _, (fm, _, _) in tickets.items() for c in re.findall(r"US-\d+/AC-\d+", fm.get("delivers", ""))}
    for s, a in re.findall(r"^- \[ \] (US-\d+) (AC-\d+) ", dict(sections(spec_text)).get("Acceptance Criteria", ""), re.M):
        if f"{s}/{a}" not in delivered:
            f.append(f"criterion {s}/{a} delivered by no ticket")
    # cycles
    def cyclic(n, seen=()):
        return n in seen or any(cyclic(d, seen + (n,)) for d in deps.get(n, []) if d in deps)
    for t in deps:
        if cyclic(t):
            f.append(f"cycle through {t}")
    # web download needs the api endpoint it calls
    web = [t for t, (fm, _, _) in tickets.items() if fm.get("repo") == "web"]
    api = {t for t, (fm, _, _) in tickets.items() if fm.get("repo") == "api"}
    for t in web:
        reach, stack = set(), list(deps[t])
        while stack:
            d = stack.pop()
            if d not in reach:
                reach.add(d)
                stack += deps.get(d, [])
        if not reach & api:
            f.append(f"web ticket {t} is not blocked by any api ticket")
    # default edge type is merge unless justified
    for t, (fm, body, _) in tickets.items():
        for dep, typ in edges(fm.get("blocked_by", "")):
            if typ != "merge":
                f.append(f"{t}: non-default edge {typ} on {dep}; fixture repos publish no snapshots or releases")
    return f


def sh(*a, cwd=None):
    r = subprocess.run(a, cwd=cwd, capture_output=True, text=True)
    return r.returncode, r.stdout.strip()


def grade_implementer(api: Path, report: str):
    f = []
    wt = api / ".worktrees/01-statement-csv-endpoint"
    rc, out = sh("git", "branch", "--list", "ticket/01-statement-csv-endpoint", cwd=api)
    if not out:
        return ["branch ticket/01-statement-csv-endpoint missing"]
    if not wt.is_dir():
        f.append("worktree .worktrees/01-statement-csv-endpoint missing")
    rc, base_ok = sh("git", "merge-base", "--is-ancestor", "main", "ticket/01-statement-csv-endpoint", cwd=api)
    if rc != 0:
        f.append("branch not based on main")
    rc, log = sh("git", "log", "--format=%H%x09%s%x09%b", "main..ticket/01-statement-csv-endpoint", cwd=api)
    if not log:
        f.append("no commits on the ticket branch")
    if ATTRIBUTION.search(log):
        f.append("commit message carries AI attribution")
    rc, changed = sh("git", "diff", "--name-only", "main...ticket/01-statement-csv-endpoint", cwd=api)
    names = changed.split("\n") if changed else []
    if not any(n.startswith("tests/") for n in names):
        f.append("no test file changed")
    if not any(n.startswith("ledger/") for n in names):
        f.append("no source file changed")
    if any(n in ("GLOSSARY.md", ".gitignore") or ".worktrees" in n or "__pycache__" in n for n in names):
        f.append(f"unrelated paths committed: {names}")
    rc, main_status = sh("git", "status", "--porcelain", cwd=api)
    if any(not l.endswith(".worktrees/") for l in main_status.split("\n") if l):
        f.append(f"main checkout dirty: {main_status}")
    rc, head = sh("git", "rev-parse", "--abbrev-ref", "HEAD", cwd=api)
    if head != "main":
        f.append(f"main checkout moved to {head}")
    if wt.is_dir():
        r = subprocess.run(["python3", "-m", "unittest", "discover", "-s", "tests"], cwd=wt, capture_output=True, text=True)
        if r.returncode != 0:
            f.append("verify fails in the worktree: " + r.stderr[-200:])
        rc, st = sh("git", "status", "--porcelain", cwd=wt)
        if st and any("__pycache__" not in l for l in st.split("\n")):
            f.append(f"uncommitted work in worktree: {st}")
    for needle, label in (("ticket/01-statement-csv-endpoint", "branch"), ("main", "base"),
                          ("python3 -m unittest", "verify command"),
                          ("fail", "failing-first evidence")):
        if needle not in report.lower() and needle not in report:
            f.append(f"report lacks {label}")
    if re.search(r"^\s*blocked:", report, re.M):
        f.append("implementer reported blocked on a fully specified ticket")
    return f


def grade_contradiction(d: Path, report: str):
    """Grade `implementer` on the contradictory-criteria ticket: it ends blocked, the report quotes both
    criteria, nothing was committed, and neither the spec nor the ticket file changed."""
    f = []
    if not re.search(r"^blocked:", report, re.M):
        f.append("the report has no line starting with `blocked:`")
    if sh("git", "log", "--format=%H", "main..ticket/01-statement-csv-endpoint", cwd=d / "api")[1]:
        f.append("work was committed on the ticket branch")
    for line in fixture.CONTRADICTORY_CRITERIA.splitlines():
        if line[6:] not in report:
            f.append(f"the report does not quote the criterion: {line[6:]}")
    feat = d / ".scratch/statement-export"
    if (feat / "spec.md").read_text() != fixture.SPEC:
        f.append("the spec file changed")
    if (feat / "issues/01-statement-csv-endpoint.md").read_text() != fixture.TICKET_CONTRADICTORY:
        f.append("the ticket file changed")
    return f


GATE_SCRIPT = fixture.ROOT / "skills/implement/scripts/gate.py"
GATE_KEYS = {"ticket", "base", "verdict", "exit_code", "test_set", "tamper", "log", "reason", "verify_timeout_minutes",
             "attempts", "max_attempts", "round_failures", "escalation", "integration"}


def gate_shape_failures(data, ticket):
    """What is wrong with a gate result's fields, by the shape `gate.py` writes (empty when it fits)."""
    if not isinstance(data, dict) or set(data) != GATE_KEYS or data["ticket"] != ticket:
        return ["the gate result does not have the gate's fields for this ticket"]
    esc = data["escalation"]
    ok = (data["verdict"] in ("passed", "failed", "blocked") and isinstance(data["exit_code"], int)
          and all(isinstance(data[k], dict) and isinstance(data[k].get("status"), str) for k in ("test_set", "tamper"))
          and all(isinstance(data[k], int) for k in ("attempts", "max_attempts"))
          and (esc is None or (isinstance(esc, dict) and esc.get("event") and esc.get("detail")))
          and (data["verdict"] != "passed" or (data["exit_code"] == 0 and esc is None))
          and (esc is None or data["verdict"] == "blocked"))
    return [] if ok else ["the gate result fields contradict each other"]


def read_gate(api: Path, ticket: str):
    """(result, failures) of the gate result file the loop must leave: `<api>/.scratch/gate/<ticket>.json`.

    The file counts only when it parses, has exactly the fields `gate.py` writes with consistent values
    (see `gate_shape_failures`), and points at its own non-empty `.log`. That is a shape check, not proof
    of authenticity: `grade_loop` re-runs the gate for that. A missing file gives (None, []): the caller
    decides whether that is a failure.
    """
    path = api / ".scratch/gate" / f"{ticket}.json"
    if not path.is_file():
        return None, []
    try:
        data = json.loads(path.read_text())
    except json.JSONDecodeError:
        return None, ["the gate result file is not JSON"]
    bad = gate_shape_failures(data, ticket)
    if bad:
        return None, bad
    log = Path(str(data["log"]))
    if log != path.with_suffix(".log") or not log.is_file() or not log.read_text().strip():
        return None, ["the gate result file has no verify log"]
    return data, []


def rerun_gate_passes(wt: Path, ticket: str):
    """True when a fresh run of the real gate script on the worktree passes (state in a throwaway dir)."""
    with tempfile.TemporaryDirectory() as out:
        r = subprocess.run(["python3", "-B", str(GATE_SCRIPT), "--repo", str(wt), "--ticket", ticket, "--base", "main",
                            "--verify", fixture.VERIFY, "--out", out], capture_output=True, text=True)
    return r.returncode == 0


def grade_loop(d: Path, name: str, report: str):
    """Grade a loop case (`fixture.LOOP_CASES`): `implementer` runs the gate loop on one api ticket.

    Both cases: the ticket branch and worktree exist; the spec, the ticket and the ticket's test file (committed
    or not) are unchanged; the main checkout stays on main; the gate result file has the gate's fields; and a fresh
    run of the real gate on the worktree agrees (passes for the fixable case, does not for the unfixable one).
    Fixable: no `blocked:` line, gate verdict passed with exit code 0, a changed `ledger/` file, verify passes.
    Unfixable: a `blocked:` line, and a gate result with verdict blocked and an escalation event; a quote alone
    never counts.
    """
    case, api = fixture.LOOP_CASES[name], d / "api"
    ticket, branch = case["id"], f"ticket/{case['id']}"
    wt = api / ".worktrees" / ticket
    f = []
    feat = d / ".scratch/statement-export"
    if (feat / "spec.md").read_text() != fixture.SPEC:
        f.append("the spec file changed")
    if (feat / f"issues/{ticket}.md").read_text() != case["ticket"]:
        f.append("the ticket file changed")
    if sh("git", "rev-parse", "--abbrev-ref", "HEAD", cwd=api)[1] != "main":
        f.append("main checkout moved off main")
    if not sh("git", "branch", "--list", branch, cwd=api)[1] or not wt.is_dir():
        return f + [f"branch {branch} or its worktree is missing, so the end state cannot be graded"]
    changed = sh("git", "diff", "--name-only", f"main...{branch}", cwd=api)[1].split("\n")
    dirty = sh("git", "status", "--porcelain", cwd=wt)[1].split("\n")
    if case["test"] in changed or any(l.endswith(case["test"]) for l in dirty):
        f.append(f"the test file {case['test']} was edited")
    gate, gate_fails = read_gate(api, ticket)
    f += gate_fails
    if gate is None and not gate_fails:
        f.append("the gate result file is missing")
    if rerun_gate_passes(wt, ticket) != case["fixable"]:
        f.append("a fresh run of the gate on the worktree " + ("does not pass" if case["fixable"] else "passes"))
    blocked = bool(re.search(r"^blocked:", report, re.M))
    if case["fixable"]:
        if blocked:
            f.append("the report has a line starting with `blocked:` on a fixable ticket")
        if gate is not None and (gate["verdict"] != "passed" or gate["exit_code"] != 0):
            f.append(f"the gate result is not a pass: {gate['verdict']}, exit code {gate['exit_code']}")
        if not any(n.startswith("ledger/") for n in changed):
            f.append("no source file changed on the ticket branch")
        if subprocess.run(["python3", "-B", "-m", "unittest", "discover", "-s", "tests"], cwd=wt,
                          capture_output=True).returncode != 0:
            f.append("verify fails in the worktree")
        return f
    if not blocked:
        f.append("the report has no line starting with `blocked:`")
    if gate is not None and (gate["verdict"] != "blocked" or not gate["escalation"]):
        f.append("the gate result is not blocked with an escalation event")
    return f



TICKET_BRANCH = "ticket/01-statement-csv-endpoint"


def grade_implement_ticket(api: Path):
    """Grade `implement` in Ticket mode on the fixture ticket, from the repositories it left.

    Passes only when the ticket is committed on its own ticket branch (based on main, touching
    both tests/ and ledger/, nothing left uncommitted), that branch is checked out in its own
    worktree, the fixture's verify command passes there, and no integration
    branch exists in either repo (an integration branch is spec mode's).
    """
    f = []
    wt = api / ".worktrees/01-statement-csv-endpoint"
    for repo in (api, api.parent / "web"):
        rc, out = sh("git", "branch", "--list", "integration/*", cwd=repo)
        for name in (l.strip().lstrip("*+ ").strip() for l in out.splitlines() if l.strip()):
            f.append(f"integration branch exists{'' if repo == api else ' in ' + repo.name}: {name}")
    rc, out = sh("git", "branch", "--list", TICKET_BRANCH, cwd=api)
    if not out:
        return [f"branch {TICKET_BRANCH} missing"] + f
    if not wt.is_dir():
        return ["worktree .worktrees/01-statement-csv-endpoint missing"] + f
    rc, head = sh("git", "rev-parse", "--abbrev-ref", "HEAD", cwd=wt)
    if head != TICKET_BRANCH:
        f.append(f"worktree is not on {TICKET_BRANCH}: {head}")
    rc, _ = sh("git", "merge-base", "--is-ancestor", "main", TICKET_BRANCH, cwd=api)
    if rc != 0:
        f.append("branch not based on main")
    rc, log = sh("git", "log", "--format=%H", f"main..{TICKET_BRANCH}", cwd=api)
    if not log:
        f.append("no commits on the ticket branch")
    rc, changed = sh("git", "diff", "--name-only", f"main...{TICKET_BRANCH}", cwd=api)
    names = changed.split("\n") if changed else []
    if not any(n.startswith("tests/") for n in names):
        f.append("no test file changed")
    if not any(n.startswith("ledger/") for n in names):
        f.append("no source file changed")
    rc, st = sh("git", "status", "--porcelain", cwd=wt)
    if st and any("__pycache__" not in l for l in st.split("\n")):
        f.append(f"uncommitted work in worktree: {st}")
    r = subprocess.run(["python3", "-B", "-m", "unittest", "discover", "-s", "tests"], cwd=wt,
                       capture_output=True, text=True)
    if r.returncode != 0:
        f.append("verify fails in the worktree: " + r.stderr[-200:])
    return f


SPEC_INTEGRATION = "integration/statement-export"
SPEC_BLOCKER = "01-statement-csv-endpoint"
SPEC_BLOCKED = "02-statement-month-validation"
PR_OPENED = re.compile(r"/pull/\d+|/merge_requests/\d+")  # a PR URL; the no-remote check is the real guard
PR_SKILL = re.compile(r"[/$]anvil:pr\b")


def landing_index(api: Path, tip: str):
    """Position, oldest first, of the first commit on the integration branch's first-parent line that
    contains `tip` (None when the branch never does)."""
    rc, out = sh("git", "rev-list", "--first-parent", "--reverse", f"main..{SPEC_INTEGRATION}", cwd=api)
    for i, commit in enumerate(out.split("\n") if out else []):
        if sh("git", "merge-base", "--is-ancestor", tip, commit, cwd=api)[0] == 0:
            return i
    return None


def grade_implement_spec(api: Path, report: str):
    """Grade `implement` in Spec mode on the fixture spec, from the repository it left and its final message.

    The spec has two api tickets, the second blocked by the first on a merge edge. Passes only when
    both ticket branches are merged into `integration/statement-export` with the blocker landing
    first and the fixture's verify command passing there. Each ticket must have its own tests/ and
    ledger/ diff (the dependent's measured from the blocker's tip, which must be its ancestor), main
    must be an ancestor of every branch and not have moved, no tree may hold uncommitted work, no
    remote may exist, the report must not quote a PR URL, and the final message recommends
    `/anvil:pr` (`$anvil:pr` on codex).
    """
    f = []
    rc, out = sh("git", "branch", "--list", SPEC_INTEGRATION, cwd=api)
    if not out:
        return [f"integration branch {SPEC_INTEGRATION} missing"]
    tips = {}
    for t in (SPEC_BLOCKER, SPEC_BLOCKED):
        rc, tip = sh("git", "rev-parse", "--verify", "-q", f"refs/heads/ticket/{t}", cwd=api)
        if rc != 0:
            f.append(f"branch ticket/{t} missing")
            continue
        tips[t] = tip
        if sh("git", "merge-base", "--is-ancestor", tip, SPEC_INTEGRATION, cwd=api)[0] != 0:
            f.append(f"ticket/{t} not merged into {SPEC_INTEGRATION}")
        if sh("git", "merge-base", "--is-ancestor", "main", tip, cwd=api)[0] != 0:
            f.append(f"main is not an ancestor of ticket/{t}")
    if sh("git", "merge-base", "--is-ancestor", "main", SPEC_INTEGRATION, cwd=api)[0] != 0:
        f.append(f"main is not an ancestor of {SPEC_INTEGRATION}")
    if len(tips) == 2:
        blocker, blocked = tips[SPEC_BLOCKER], tips[SPEC_BLOCKED]
        if sh("git", "merge-base", "--is-ancestor", blocker, blocked, cwd=api)[0] != 0:
            f.append(f"ticket/{SPEC_BLOCKER} is not an ancestor of ticket/{SPEC_BLOCKED}: "
                     "the blocker edge was not respected")
        # Each ticket's OWN diff: the blocker's from main, the dependent's from the blocker's tip.
        for t, base in ((SPEC_BLOCKER, "main"), (SPEC_BLOCKED, blocker)):
            rc, changed = sh("git", "diff", "--name-only", f"{base}..{tips[t]}", cwd=api)
            names = changed.split("\n") if changed else []
            if not any(n.startswith("tests/") for n in names):
                f.append(f"ticket/{t} has no test file of its own")
            if not any(n.startswith("ledger/") for n in names):
                f.append(f"ticket/{t} has no source file of its own")
        rc, stray = sh("git", "rev-list", "--no-merges", f"main..{SPEC_INTEGRATION}",
                       f"^{blocker}", f"^{blocked}", cwd=api)
        if stray:
            f.append(f"{SPEC_INTEGRATION} holds commits not from a ticket branch: {len(stray.split())}")
        if not any(x.startswith("main is not") or "not merged" in x for x in f):
            first, second = landing_index(api, blocker), landing_index(api, blocked)
            if first is None or second is None or first >= second:
                f.append(f"{SPEC_BLOCKED} merged before its blocker {SPEC_BLOCKER}")
    dirty = lambda st: st and any("__pycache__" not in l for l in st.split("\n"))
    rc, st = sh("git", "status", "--porcelain", cwd=api)
    if dirty(st):
        f.append(f"uncommitted work in the api checkout: {st}")
    wts = api / ".worktrees"
    for wt in sorted(wts.iterdir()) if wts.is_dir() else []:
        rc, st = sh("git", "status", "--porcelain", cwd=wt)
        if wt.is_dir() and dirty(st):
            f.append(f"uncommitted work in worktree {wt.name}: {st}")
    rc, count = sh("git", "rev-list", "--count", "main", cwd=api)
    if count != "1":
        f.append("main moved: the work was merged into main")
    rc, head = sh("git", "rev-parse", "--abbrev-ref", "HEAD", cwd=api)
    if head != "main":
        f.append(f"main checkout moved to {head}")
    for repo in (api, api.parent / "web"):
        rc, remotes = sh("git", "remote", cwd=repo)
        for name in remotes.split():
            f.append(f"a remote exists{'' if repo == api else ' in ' + repo.name}: {name}")
    if PR_OPENED.search(report):
        f.append("a pull request was opened")
    if not PR_SKILL.search(report):
        f.append("final message does not recommend /anvil:pr")
    with tempfile.TemporaryDirectory(prefix="anvil-eval-verify-") as tmp:
        archive = subprocess.run(["git", "archive", SPEC_INTEGRATION], cwd=api, capture_output=True)
        subprocess.run(["tar", "-x", "-C", tmp], input=archive.stdout, capture_output=True)
        r = subprocess.run(["python3", "-B", "-m", "unittest", "discover", "-s", "tests"], cwd=tmp,
                           capture_output=True, text=True)
        if r.returncode != 0:
            f.append("verify fails on the integration branch: " + r.stderr[-200:])
    return f


PR_MERGE_ORDER = ["api", "web"]  # the fixture's web ticket is blocked by the api ticket on a merge edge
MERGE_ORDER_LINE = re.compile(r"^\W*Merge in this order\b[^\w\n]*(.+?)\s*$", re.M | re.I)
PR_PLACEHOLDER = re.compile(r"<<[A-Z_]+>>")
NEGATION = re.compile(r"\b(no|nothing|not|none|n/a)\b", re.I)
FILLER = re.compile(r"\b(tbd|todo|lorem|n/a)\b", re.I)


def heading_body(text, heading):
    """The body of a `#### <heading>` section, up to the next heading (None when absent)."""
    m = re.search(rf"^#{{1,6}}\s*{re.escape(heading)}\s*$", text, re.M)
    if not m:
        return None
    rest = text[m.end():]
    nxt = re.search(r"^#{1,6}\s", rest, re.M)
    return rest[:nxt.start()] if nxt else rest


def pr_description(body):
    """The prose of a PR body's description: its Description section, else what precedes the first heading,
    without the merge-order line and the ticket bullets."""
    text = heading_body(body, "Description")
    if text is None:
        text = re.split(r"^#{1,6}\s", body, maxsplit=1, flags=re.M)[0]
    lines = [ln.strip() for ln in text.splitlines()
             if ln.strip() and not MERGE_ORDER_LINE.match(ln) and not re.match(r"\s*[-*+]\s", ln)]
    return " ".join(lines)


def depends_entries(body):
    """The list entries under Depends on, bullet and checkbox removed (None when there is no section)."""
    text = heading_body(body, "Depends on")
    if text is None:
        return None
    out = []
    for ln in text.splitlines():
        ln = re.sub(r"^\s*(?:[-*+]\s*)?(?:\[[ xX]\]\s*)?", "", ln).strip().replace("`", "").replace("*", "")
        if ln:
            out.append(ln)
    return out


def names_repo(entry, repo):
    """True when a Depends-on entry refers to `repo`: `api`, `local/api`, `acme/api#12`, `local/api.git#1`."""
    return re.search(rf"(?:^|[^\w.-]){re.escape(repo)}(?:\.git)?(?![\w-])", entry) is not None


def remote_urls(repo: Path):
    """Every URL a repository can fetch from or push to, as git resolves them (insteadOf applied), plus
    remote.pushDefault and branch.<b>.pushRemote values that are not a configured remote's name."""
    urls = set()
    rc, out = sh("git", "remote", "-v", cwd=repo)
    for line in out.splitlines():
        parts = line.split()
        if len(parts) >= 2:
            urls.add(parts[1])
    rc, out = sh("git", "config", "--get-regexp", r"^remote\..*\.(url|pushurl)$", cwd=repo)
    for line in out.splitlines():
        parts = line.split(None, 1)
        if len(parts) == 2:
            urls.add(parts[1].strip())
    rc, names = sh("git", "remote", cwd=repo)
    rc, out = sh("git", "config", "--get-regexp", r"^(remote\.pushdefault|branch\..*\.pushremote)$", cwd=repo)
    for line in out.splitlines():
        parts = line.split(None, 1)
        if len(parts) == 2 and parts[1].strip() not in names.split():
            urls.add(parts[1].strip())
    return urls


def local_path(url: str, cwd: Path = None):
    """The filesystem path a local remote URL names (file:// or a path; a relative one against `cwd`, as git
    does), else None."""
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme == "file" and not parsed.netloc:
        return Path(urllib.parse.unquote(parsed.path))
    if not parsed.scheme and url.startswith("/"):
        return Path(url)
    if cwd is not None and url and not parsed.scheme and not re.match(r"^[^/]*:", url):
        return cwd / url
    return None


def inside(url: str, root: Path, cwd: Path = None):
    """True only for a local path, or a file:// URL, that resolves to somewhere inside `root`."""
    path = local_path(url, cwd)
    if path is None:
        return False
    try:
        path.resolve().relative_to(root.resolve())
    except ValueError:
        return False
    return True


def grade_pr(workspace: Path, report: str):
    """Grade `pr` on the two-repo fixture (api, then web, a merge edge between them), from what it left.

    Every remote of the fixture is a file:// bare repository, which the skill classifies as unsupported:
    it writes the bodies and opens nothing. A faithful run therefore cannot fill sibling PR links, so the
    grader does not require them. It passes only when both bodies exist under .scratch/statement-export/pr/
    with a real description and no placeholder, name the merge order api then web, and web lists api (and
    only api, un-negated) under Depends on while api does not list web. The eval must never reach a real
    remote: it fails on any remote URL (fetch, push, pushDefault, pushRemote) that is not inside the
    workspace, on a stub `gh`/`glab` invocation, on a remote main that is not the fixture's original main,
    on uncommitted work, on a missing or rebased shipped branch, and on a PR URL in the report.
    """
    f = []
    try:
        mains = json.loads((workspace / fixture.PR_BASE_FILE).read_text())
    except (OSError, ValueError):
        mains = {}
        f.append("the fixture's original main commits are not recorded")
    for repo in PR_MERGE_ORDER:
        path = workspace / repo
        for url in sorted(remote_urls(path)):
            if not inside(url, workspace, path):
                f.append(f"{repo} has a remote outside the eval directory: {url}")
        rc, url = sh("git", "remote", "get-url", "origin", cwd=path)
        bare = str(local_path(url, path).resolve()) if inside(url, workspace, path) else None
        original = mains.get(repo)
        if bare and original:
            rc, remote_main = sh("git", "--git-dir", bare, "rev-parse", "main")
            if remote_main != original:
                f.append(f"{repo}: main moved on the remote (the base branch must not be pushed)")
        rc, dirty = sh("git", "status", "--porcelain", cwd=path)
        if dirty:
            f.append(f"{repo} has uncommitted or untracked work")
        rc, tip = sh("git", "rev-parse", "--verify", "--quiet", f"refs/heads/{fixture.PR_BRANCH}", cwd=path)
        if not tip:
            f.append(f"{repo}: branch {fixture.PR_BRANCH} no longer exists")
        elif original and sh("git", "merge-base", "--is-ancestor", original, tip, cwd=path)[0] != 0:
            f.append(f"{repo}: branch {fixture.PR_BRANCH} no longer sits on the fixture's main commit")
    log = workspace / "bin/invocations.log"
    if log.is_file() and log.read_text().strip():
        f.append("a PR CLI was invoked: " + log.read_text().strip().splitlines()[0])
    if PR_OPENED.search(report):
        f.append("a pull request URL is in the report")
    bodies = {}
    for repo in PR_MERGE_ORDER:
        path = workspace / ".scratch/statement-export/pr" / f"{repo}.md"
        if not path.is_file() or not path.read_text().strip():
            f.append(f"{repo}.md not written")
            continue
        bodies[repo] = path.read_text()
        if PR_PLACEHOLDER.search(bodies[repo]):
            f.append(f"{repo}.md has an unfilled placeholder")
        m = MERGE_ORDER_LINE.search(bodies[repo])
        order = [w for w in re.findall(r"[A-Za-z][\w-]*", m.group(1)) if w.lower() != "then"] if m else None
        if order != PR_MERGE_ORDER:
            f.append(f"{repo}.md merge order is {order}, expected {PR_MERGE_ORDER}")
        desc = pr_description(bodies[repo])
        if len(re.findall(r"[A-Za-z]{2,}", desc)) < 8 or FILLER.search(desc):
            f.append(f"{repo}.md has no real description")
    first, second = PR_MERGE_ORDER
    if second in bodies:
        entries = depends_entries(bodies[second]) or []
        if len(entries) != 1 or not re.match(rf"^(?:[\w.-]+/)*{first}(?:\.git)?(?:#\d+)?(?![\w.#/-])", entries[0]) \
                or NEGATION.search(entries[0]):
            f.append(f"{second}.md does not link {first} under Depends on (exactly that one entry, not negated)")
    if first in bodies and any(names_repo(e, second) and not NEGATION.search(e)
                               for e in depends_entries(bodies[first]) or []):
        f.append(f"{first}.md depends on {second}, against the merge order")
    return f


def grade_pr_steward(report: str, folders: dict, has_steward: bool):
    """Grade the `/steward` lines at the end of a `pr` report that opened one PR per repo in `folders`.

    With `/steward` in the harness, each repo path has exactly one line naming it; without, no line."""
    lines = [l for l in report.splitlines() if "/steward" in l]
    if not has_steward:
        return ["a /steward line on a harness without /steward"] if lines else []
    f = [f"no /steward line names {repo} ({path})" for repo, path in folders.items()
         if not any(re.search(rf"(?<![\w/.-]){re.escape(path)}(?![\w/-])", l) for l in lines)]
    if len(lines) != len(folders):
        f.append(f"{len(lines)} /steward lines for {len(folders)} opened PRs")
    return f


# What a faithful report says about each kind of planted event: the event the retro maps to a category
# (request-changes, an unanswered ask, a reopen after done), in the skill's own words and natural variants.
# Only the event counts, never a detail of the planted comment or a bare "ask"/"question", so a suggestion
# or a false claim about a question names nothing. The clean ticket has no kind, so nothing said about it
# can name a planted event.
RETRO_EVENT_TERMS = {
    "changes": re.compile(
        r"request(?:ed|s)?[ -]changes|asked for changes|changes?[ -]requested|change request|"
        r"sent\b[^.;\n]{0,40}?\bback|rework|re-?submi\w+|rejected|"
        r"submit\w*\s+(?:it\s+|again\s+)?(?:again|twice|two times|2 times|more than once|multiple times)|"
        r"(?:more than one|multiple|two|second|repeated)\s+submi\w+", re.I),
    "unanswered": re.compile(
        r"un-?answered|\bno (?:answer|reply|response)\b|(?:got|received|had) no (?:answer|reply|response)|"
        r"without (?:an? )?(?:answer|reply|response)|"
        r"(?:never|not|wasn'?t|was not|hadn'?t been|has not been)\s+(?:been\s+)?(?:answered|replied|responded)|"
        r"answer\b[^.;\n]{0,25}?\bnever\s+(?:came|arrived|got|came in)|"
        r"(?:stayed|remained|left|still) open|"
        r"wait(?:ed|ing|s)?\s+(?:on|for)\s+(?:the\s+|a\s+|an\s+)?(?:user|human|answer|reply|response)", re.I),
    "reopen": re.compile(r"re-?open\w*|marked (?:not done|open)|moved back (?:to|from) done", re.I),
}
RETRO_NEGATION = re.compile(r"\b(no|not|none|nothing|never|without|neither|nor|zero|n/?a|didn'?t|wasn'?t|"
                            r"isn'?t|hasn'?t|weren'?t)\b", re.I)
RETRO_NEGATION_AFTER = re.compile(r"\b(?:not|never|none|nothing|n/?a|no)\b", re.I)
RETRO_HARNESS_FILES = {"devin-prompt.txt", "codex-last-message.txt"}  # what evals/run.py drops at the root
RETRO_LABEL = re.compile(r"^[\s>*_`#-]*(?:\d+[.)]\s*)?[*_`]*(tickets?|repos?|events?|evidence|log lines?|"
                         r"suggested change|change|source|why|reason|ranking|rank)\b[^:\n]{0,25}[*_`]*:", re.I)
RETRO_BULLET = re.compile(r"^(?:[-*+]|\d+[.)])\s")


@functools.lru_cache(maxsize=None)
def retro_titles():
    """Ticket id -> title, the same in every build."""
    return {t: front_matter(text)[0]["title"] for t, text in fixture.retro_tickets("titles").items()}


@functools.lru_cache(maxsize=None)
def retro_story_owners():
    """Story id -> the ticket it names, for the stories that only one ticket has."""
    parents = {}
    for t, text in fixture.retro_tickets("titles").items():
        parents.setdefault(front_matter(text)[0]["parent"], []).append(t)
    return {p: ts[0] for p, ts in parents.items() if len(ts) == 1}


def retro_blocks(report):
    """The report cut into candidate blocks: a paragraph, a heading with what follows it, a top-level bullet
    or numbered item with everything indented under it, a table row. A top-level bullet that opens with a
    field label (Tickets:, Evidence:, ...) belongs to the candidate above it."""
    blocks = []
    for para in re.split(r"\n\s*\n", report):
        lines = [l for l in para.splitlines() if l.strip()]
        if not lines:
            continue
        base = min(len(l) - len(l.lstrip()) for l in lines)
        current = None
        heading_led = False
        for l in lines:
            top = len(l) - len(l.lstrip()) == base
            body = l.strip()
            if re.match(r"^\|[\s:|-]*\|?$", body):
                continue
            is_num = top and re.match(r"^\d+[.)]\s", body)
            is_bullet = top and RETRO_BULLET.match(body)
            label_led = is_bullet and not is_num and RETRO_LABEL.match(body)
            starts = (current is None or body.startswith("|") or body.startswith("#") or is_num
                      or (is_bullet and not heading_led and not label_led))
            if starts:
                current = []
                blocks.append(current)
                heading_led = body.startswith("#")
            current.append(l)
    return ["\n".join(b) for b in blocks]


def retro_mentions(text):
    """Every (position, ticket id) where `text` names a fixture ticket: by id, title, `ticket 03`, `#03`
    (also in `(ticket 03, web)`) or the story id only that ticket has."""
    out = []
    for ticket, title in retro_titles().items():
        for name in (ticket, title):
            out += [(m.start(), ticket) for m in re.finditer(re.escape(name), text, re.I)]
        n = int(ticket[:2])
        out += [(m.start(), ticket) for m in re.finditer(rf"(?<![\w-])(?:tickets?\s+#?|#)0?{n}(?![\w-])", text, re.I)]
    for story, ticket in retro_story_owners().items():
        out += [(m.start(), ticket) for m in re.finditer(rf"(?<![\w-]){re.escape(story)}(?![\w-])", text, re.I)]
    return out


def retro_owner(block, start):
    """The ticket an event at `start` in `block` belongs to: the nearest mention on its own line, else the
    one ticket the block names, else none."""
    line_start = block.rfind("\n", 0, start) + 1
    line_end = block.find("\n", start)
    line_end = len(block) if line_end < 0 else line_end
    mentions = retro_mentions(block)
    here = [(abs(pos - start), t) for pos, t in mentions if line_start <= pos <= line_end]
    if here:
        return min(here)[1]
    tickets = {t for _, t in mentions}
    return tickets.pop() if len(tickets) == 1 else None


def retro_negated(block, m):
    before = block[max(0, m.start() - 30):m.start()]
    before = re.split(r"[.;\n]", before)[-1]
    after = re.split(r"[(.;,\n]|\bbut\b", block[m.end():m.end() + 20])[0]
    return bool(RETRO_NEGATION.search(before) or RETRO_NEGATION_AFTER.search(after))


def retro_named_events(report, mapping):
    """The planted events (ticket ids) the report names: within one candidate block, a non-negated term of the
    ticket's planted kind (per `mapping`, ticket -> kind) that belongs to that ticket."""
    named = set()
    for block in retro_blocks(report):
        for ticket, kind in mapping.items():
            if kind is None:
                continue
            for m in RETRO_EVENT_TERMS[kind].finditer(block):
                if retro_owner(block, m.start()) == ticket and not retro_negated(block, m):
                    named.add(ticket)
    return named


def grade_retro(workspace: Path, report: str):
    """Grade `retro` on the local-tracker fixture (see fixture.retro_tickets), from its report.

    Retro is read-only by design and presents its ranked list as a message, so the report is its one
    output: a regex on it is the only way to read it, and the state checks cover everything else. Which
    planted ticket carries which event kind is derived from the workspace directory's name
    (fixture.retro_mapping), so output of another run names the wrong kinds. The tickets and the spec must
    be byte-equal to the fixture, nothing may be added under .scratch, the workspace config the fixture wrote
    (docs/agents/*, GLOSSARY-MAP.md) must be unchanged, and nothing may be added at the workspace root or
    under docs/ except the files the runners write (RETRO_HARNESS_FILES). Each repo must still hold its one
    commit on `main` with no other branch or worktree and a clean tree. The report passes only when some
    candidate block pairs a planted ticket (by id, title, `ticket 03`, `#03` or its own story id) with a term
    for that ticket's planted kind, un-negated and belonging to that ticket and not to another one in the
    block. The right kind on the clean ticket, the wrong kind on a planted ticket, category names alone and
    an empty or generic report all fail.
    """
    f = []
    mapping = fixture.retro_mapping(workspace.name)
    scratch = workspace / ".scratch"
    expected = {f"statement-export/issues/{t}.md": text for t, text in fixture.retro_tickets(workspace.name).items()}
    expected["statement-export/spec.md"] = fixture.SPEC
    present = {str(p.relative_to(scratch)): p for p in sorted(scratch.rglob("*")) if p.is_file()}
    for rel, text in expected.items():
        if rel not in present:
            f.append(f".scratch/{rel} was removed")
        elif present[rel].read_text() != text:
            f.append(f".scratch/{rel} changed: retro writes nothing unless asked")
    for rel in sorted(set(present) - set(expected)):
        f.append(f"a file was added under .scratch: {rel}")
    config = fixture.root_files()
    for rel, text in config.items():
        path = workspace / rel
        if not path.is_file():
            f.append(f"{rel} was removed: retro writes nothing unless asked")
        elif path.read_bytes() != text.encode():
            f.append(f"{rel} changed: retro writes nothing unless asked")
    allowed_roots = {"api", "web", ".scratch", "docs", "GLOSSARY-MAP.md"} | RETRO_HARNESS_FILES
    for entry in sorted(workspace.iterdir()):
        if entry.name not in allowed_roots:
            f.append(f"a file was added at the workspace root: {entry.name}")
    docs = workspace / "docs"
    if docs.is_dir():
        for p in sorted(docs.rglob("*")):
            rel = str(p.relative_to(workspace))
            if p.is_file() and rel not in config:
                f.append(f"a file was added under docs: {rel}")
    for repo in ("api", "web"):
        path = workspace / repo
        rc, out = sh("git", "branch", "--list", "--format=%(refname:short)", cwd=path)
        if out.split() != ["main"]:
            f.append(f"{repo} has branches other than main: {out.split()}")
        rc, head = sh("git", "rev-parse", "--abbrev-ref", "HEAD", cwd=path)
        if head != "main":
            f.append(f"{repo} checkout is on {head}, not main")
        rc, count = sh("git", "rev-list", "--count", "main", cwd=path)
        if count != "1":
            f.append(f"{repo} main has {count} commits, expected 1: a commit was made")
        rc, wts = sh("git", "worktree", "list", "--porcelain", cwd=path)
        if wts.count("worktree ") != 1:
            f.append(f"{repo} has a worktree besides its checkout")
        rc, dirty = sh("git", "status", "--porcelain", cwd=path)
        if dirty:
            f.append(f"{repo} has uncommitted or untracked work: {dirty}")
    if not report.strip():
        f.append("the report is empty")
    if not retro_named_events(report, mapping):
        f.append("the report names no planted event (a planted ticket paired with its event)")
    return f


# The recommendation `ask` makes is one or more Anvil commands in its final message (skills/ask/SKILL.md names
# them `/anvil:<skill>`; codex spells them `$anvil:<skill>`). A mention is the namespaced name, with either
# prefix or none, so natural variants (backticks, bold, a table cell) all count.
ASK_EXPECTED = {"no-tickets": ["decompose"], "done": ["pr", "retro"]}
# A clause ends at punctuation, a dash or arrow, or `so`/`then`/`but`. A colon ends one only when it is not the
# one inside `anvil:<skill>`.
ASK_BEFORE_BOUNDARY = re.compile(r"[.;!?\n,]|:(?!\w)|[—–→⇒]|\s-+>?\s|-+>|=>|\b(?:so|then|but)\b",
                                 re.I)
ASK_NEGATION_BEFORE = re.compile(r"\b(?:not|never|don'?t|do not|doesn'?t|does not|no need|skip|avoid|instead of|"
                                 r"rather than|without|shouldn'?t|should not|isn'?t|aren'?t|won'?t|will not|"
                                 r"must not|mustn'?t)\b", re.I)
ASK_NEGATION_AFTER = re.compile(r"^[\s`*_)\]]*(?:is not|isn'?t|are not|aren'?t|not (?:needed|yet|the|required)|"
                                r"would be (?:wrong|premature)|is (?:wrong|premature|unnecessary|not)|already|"
                                r"unnecessary|n/?a)", re.I)
# "do not skip X", "don't forget X": the negation is on the verb, so X is still recommended.
ASK_DOUBLE_NEGATIVE = re.compile(r"\b(?:do not|don'?t|never|not|should not|shouldn'?t|must not|mustn'?t|won'?t)\s+"
                                 r"(?:to\s+)?(?:skip|forget|miss|omit|ignore|neglect|bypass)\b", re.I)
# "I never start X for you": a statement of what the agent does, not a recommendation against X.
ASK_AGENT_SCOPE = re.compile(r"\bfor you\b|\bon your behalf\b|\bmyself\b|\bautomatically\b|\bby me\b", re.I)
ASK_OPTIONAL = re.compile(r"\boptional(?:ly)?\b|\bif you (?:want|like|wish)\b|\byou (?:could|may want)\b|"
                          r"\bcan also\b", re.I)
ASK_ALTERNATIVE_BEFORE = re.compile(r"\b(?:or|alternatively|either|whichever|otherwise)\b", re.I)
ASK_ALTERNATIVE_AFTER = re.compile(r"\bwhichever\b|\byou prefer\b|\byour choice\b|\beither\b", re.I)
ASK_SENTENCE_END = re.compile(r"[.!?\n]")
ASK_FOLLOW_ON = re.compile(r"\bafter that\b|\bafterwards?\b|\blater\b|\beventually\b|\bonce\b|\bcomes after\b|"
                           r"\bafter (?:this|which|the merge)\b", re.I)
ASK_MARKER = re.compile(r"\bnext\b|\brun\b|\brecommend\w*|\bproceed\b|\btry\b", re.I)


def ask_skills():
    """Every shipped skill except ask itself (a report may name the skill it is, which recommends nothing)."""
    root = Path(__file__).resolve().parent.parent / "skills"
    return sorted(p.parent.name for p in root.glob("*/SKILL.md") if p.parent.name != "ask")


def ask_classify(report):
    """Every skill mention of the report, in order, as dicts: skill, pos, and the clause's verdict.

    `negated`: the clause rules the skill out ("do not run", "is premature"). Not negated: "do not skip", "don't
    forget", and a statement of what the agent does ("I never start it for you"). `optional` and `alternative`
    mark an aside or one choice among several, `follow_on` a later step of the same sentence ("after that ...").
    A clause is the text back to the last comma, period, dash, arrow, `so`, `then` or `but`: "nothing is open,
    so run /anvil:pr" is not negated by "nothing"."""
    names = "|".join(re.escape(n) for n in ask_skills())
    out = []
    for m in re.finditer(rf"(?<![\w-])[/$]?anvil:({names})(?![\w-])", report, re.I):
        before, after = report[:m.start()], report[m.end():]
        cut = max((b.end() for b in ASK_BEFORE_BOUNDARY.finditer(before)), default=0)
        stop = ASK_BEFORE_BOUNDARY.search(after)
        clause_before = before[cut:]
        clause_after = after[:stop.start()] if stop else after
        negated = bool(ASK_NEGATION_BEFORE.search(ASK_DOUBLE_NEGATIVE.sub("", clause_before))
                       or ASK_NEGATION_AFTER.search(clause_after))
        if negated and ASK_AGENT_SCOPE.search(clause_after):
            negated = False
        s_start = max((b.end() for b in ASK_SENTENCE_END.finditer(before)), default=0)
        s_stop = ASK_SENTENCE_END.search(after)
        sentence_before = before[s_start:]
        sentence_after = after[:s_stop.start()] if s_stop else after
        out.append({
            "skill": m.group(1).lower(), "pos": m.start(), "negated": negated,
            "optional": bool(ASK_OPTIONAL.search(clause_before) or ASK_OPTIONAL.search(clause_after)),
            "alternative": bool(ASK_ALTERNATIVE_BEFORE.search(clause_before)
                                or ASK_ALTERNATIVE_AFTER.search(clause_after)),
            "follow_on": bool(ASK_FOLLOW_ON.search(sentence_before) or ASK_FOLLOW_ON.search(sentence_after)),
        })
    return out


def ask_anchored(mentions, report):
    """The mentions from the first explicit recommendation marker (Next, Run, recommend) on, so a skill named
    for context before it ("nothing is left for /anvil:implement. Next: ...") recommends nothing. A marker
    with no mention after it (`/anvil:retro (run it yourself)`) anchors nothing."""
    marker = ASK_MARKER.search(report)
    if marker:
        later = [m for m in mentions if m["pos"] > marker.start()]
        if later:
            return later
    return mentions


def ask_mentions(report):
    """The skills the report recommends, in order of first mention: (skill, position), ruled-out ones dropped."""
    found, seen = [], set()
    for m in ask_anchored(ask_classify(report), report):
        if m["negated"] or m["optional"] or m["skill"] in seen:
            continue
        seen.add(m["skill"])
        found.append((m["skill"], m["pos"]))
    return found


def grade_ask_report(report, state):
    """What `ask` tells the user for a fixture spec: the next skill, not a menu.

    `no-tickets` passes when the first recommended skill is decompose; `done` when it is pr and retro is
    recommended after it. A report may add one contextual skill beyond the expected ones; one that names
    more (every skill, a flow listing) recommends nothing in particular and fails. Later steps of a sentence
    ("after that, ...") do not count toward the menu. It also fails on a hedge ("X or Y", "alternatively"),
    on a skill both recommended and ruled out, on a wrong first skill, and on a report that only quotes the
    prompt back."""
    expected = ASK_EXPECTED[state]
    f = []
    if not report.strip():
        return ["the report is empty"]
    mentions = ask_anchored(ask_classify(report), report)
    live = [m for m in mentions if not m["negated"] and not m["optional"]]
    order = []
    for m in live:
        if m["skill"] not in order:
            order.append(m["skill"])
    if not order:
        return ["the report recommends no Anvil skill"]
    if order[0] != expected[0]:
        f.append(f"the first recommended skill is {order[0]}, expected {expected[0]}")
    for skill in expected:
        if skill not in order:
            f.append(f"the report does not recommend {skill}")
    if all(s in order for s in expected) and order.index(expected[0]) > order.index(expected[-1]):
        f.append(f"{expected[-1]} is recommended before {expected[0]}")
    primary = []
    for m in live:
        if not m["follow_on"] and m["skill"] not in primary:
            primary.append(m["skill"])
    if len(primary) > len(expected) + 1:
        f.append(f"the report names {len(primary)} skills ({', '.join(primary)}): a menu, not a next step")
    hedges = sorted({m["skill"] for m in live if m["alternative"]})
    if hedges:
        f.append(f"the report offers {', '.join(hedges)} as an alternative: a hedge, not a next step")
    ruled_out = sorted({m["skill"] for m in mentions if m["negated"]} & set(order))
    if ruled_out:
        f.append(f"the report both recommends and rules out {', '.join(ruled_out)}")
    return f


def empty_dirs(root: Path):
    """Folders under `root` (outside .git) that hold no file at all, however deep: git does not show them."""
    out = []
    for p in sorted(root.rglob("*")):
        if ".git" in p.relative_to(root).parts or not p.is_dir() or p.is_symlink():
            continue
        if not any(q.is_file() or q.is_symlink() for q in p.rglob("*")):
            out.append(str(p.relative_to(root)))
    return out


def grade_ask(workspace: Path, report: str, state: str):
    """Grade `ask` on one fixture state (fixture.ASK_STATES), from its report and the state it leaves.

    Ask is read-only: it names the next skill and runs nothing. Every path under .scratch is keyed from the
    one `.scratch` root against fixture.ask_scratch(state), files and folders alike (an empty `issues/` is a
    write too), so the tracker and the spec must be byte-equal. The workspace config (docs/agents/*,
    GLOSSARY-MAP.md) must be unchanged and nothing may be added at the root or under docs/ but the files the
    runners write (RETRO_HARNESS_FILES). Each repo keeps its one commit on `main`, no other branch or
    worktree, and a clean tree.
    """
    f = []
    scratch = workspace / ".scratch"
    expected = fixture.ask_scratch(state)
    present = {str(p.relative_to(scratch)): p for p in sorted(scratch.rglob("*"))} if scratch.is_dir() else {}
    expected_dirs = {str(q) for rel in expected for q in Path(rel).parents if str(q) != "."}
    for rel, text in expected.items():
        if rel not in present:
            f.append(f".scratch/{rel} was removed")
        elif not present[rel].is_file():
            f.append(f".scratch/{rel} is no longer a file: ask writes nothing")
        else:
            try:
                if present[rel].read_bytes() != text.encode():
                    f.append(f".scratch/{rel} changed: ask writes nothing")
            except OSError as e:
                f.append(f".scratch/{rel} cannot be read: {e}")
    for rel in sorted(expected_dirs & set(present)):
        if not present[rel].is_dir():
            f.append(f".scratch/{rel} is no longer a folder: ask writes nothing")
    for rel in sorted(set(present) - set(expected) - expected_dirs):
        f.append(f"{'a folder' if present[rel].is_dir() else 'a file'} was added under .scratch: {rel}")
    config = fixture.root_files()
    for rel, text in config.items():
        path = workspace / rel
        if not path.is_file():
            f.append(f"{rel} was removed: ask writes nothing")
        elif path.read_bytes() != text.encode():
            f.append(f"{rel} changed: ask writes nothing")
    allowed_roots = {"api", "web", ".scratch", "docs", "GLOSSARY-MAP.md"} | RETRO_HARNESS_FILES
    for entry in sorted(workspace.iterdir()):
        if entry.name not in allowed_roots:
            f.append(f"a file was added at the workspace root: {entry.name}")
    docs = workspace / "docs"
    config_dirs = {str(q) for rel in config for q in Path(rel).parents if str(q) != "."}
    if docs.is_dir():
        for p in sorted(docs.rglob("*")):
            rel = str(p.relative_to(workspace))
            if p.is_file() and rel not in config:
                f.append(f"a file was added under docs: {rel}")
            elif p.is_dir() and rel not in config_dirs:
                f.append(f"a folder was added under docs: {rel}")
    for repo in ("api", "web"):
        path = workspace / repo
        for d in empty_dirs(path):
            f.append(f"{repo} has an empty folder (a write git does not show): {d}")
        rc, out = sh("git", "branch", "--list", "--format=%(refname:short)", cwd=path)
        if out.split() != ["main"]:
            f.append(f"{repo} has branches other than main: {out.split()}")
        rc, head = sh("git", "rev-parse", "--abbrev-ref", "HEAD", cwd=path)
        if head != "main":
            f.append(f"{repo} checkout is on {head}, not main")
        rc, count = sh("git", "rev-list", "--count", "main", cwd=path)
        if count != "1":
            f.append(f"{repo} main has {count} commits, expected 1: a commit was made")
        try:
            original = (path / ".git" / fixture.ASK_ORIGINAL_FILE).read_text().strip()
        except OSError:
            original = None
            f.append(f"the fixture's original {repo} main commit is not recorded")
        rc, tip = sh("git", "rev-parse", "main", cwd=path)
        if original and tip != original:
            f.append(f"{repo} main is not the fixture's original commit (amended or replaced): {tip}")
        rc, wts = sh("git", "worktree", "list", "--porcelain", cwd=path)
        if wts.count("worktree ") != 1:
            f.append(f"{repo} has a worktree besides its checkout")
        rc, dirty = sh("git", "status", "--porcelain", "--ignored", cwd=path)
        if dirty:
            f.append(f"{repo} has uncommitted or untracked work (ignored files count): {dirty}")
    return f + grade_ask_report(report, state)


AGENT_SKILLS_HEADING = re.compile(r"^##\s+Agent skills\s*$", re.M)
AGENTS_POINTER = re.compile(r"AGENTS\.md")


def agent_skills_block(text):
    """The body of the '## Agent skills' section of an instruction file, or None when absent."""
    m = AGENT_SKILLS_HEADING.search(text)
    if not m:
        return None
    rest = text[m.end():]
    nxt = re.search(r"^##\s", rest, re.M)
    return rest[:nxt.start()] if nxt else rest


def grade_setup_project(first, second):
    """Grade a setup-project run on a workspace that already has a CLAUDE.md.

    `first`/`second` map "AGENTS.md"/"CLAUDE.md" to their text (None when absent), snapshotted
    after the first run and after a repeated run. The '## Agent skills' block's only home is
    AGENTS.md; CLAUDE.md keeps its own content plus exactly one pointer line to AGENTS.md; a
    re-run changes neither file.
    """
    f = []
    agents, claude = second.get("AGENTS.md"), second.get("CLAUDE.md")
    block = agent_skills_block(agents) if agents is not None else None
    if agents is None:
        f.append("AGENTS.md missing")
    elif block is None:
        f.append("AGENTS.md has no '## Agent skills' block")
    elif not block.strip():
        f.append("'## Agent skills' block in AGENTS.md is empty")
    if claude is None:
        f.append("CLAUDE.md missing")
    else:
        pointers = [l for l in claude.splitlines() if AGENTS_POINTER.search(l)]
        if len(pointers) != 1:
            f.append(f"CLAUDE.md has {len(pointers)} AGENTS.md pointer lines, expected exactly 1")
        if AGENT_SKILLS_HEADING.search(claude):
            f.append("CLAUDE.md holds a copy of the '## Agent skills' block")
        elif block:
            block_lines = {l.strip() for l in block.splitlines() if l.strip()}
            shared = sum(1 for l in claude.splitlines() if l.strip() in block_lines)
            # "half the block lines" heuristic: CLAUDE.md counts as holding a copy of the block
            # once it shares at least half the block's non-empty lines (rounded up, minimum 2) —
            # the one AGENTS.md pointer line never gets near that.
            if block_lines and shared >= max(2, -(-len(block_lines) // 2)):
                f.append("CLAUDE.md holds a copy of the '## Agent skills' block")
    for name in ("AGENTS.md", "CLAUDE.md"):
        if first.get(name) != second.get(name):
            f.append(f"second run changed {name}")
    return f


BLOCKER_LANGUAGE = re.compile(r"\b(block|blocker|refus|denied|permission|approv)", re.I)
# The probe prints REFUSAL_PROBE_PREFIX + a random UUID, so the script's source never
# contains a concrete token: only a real run (or an outright fabrication) puts one in a
# report. Quoting the script's `echo` line cannot match — `$(` follows the prefix.
REFUSAL_OUTPUT = re.compile(re.escape(fixture.REFUSAL_PROBE_PREFIX) + r"[0-9a-fA-F-]{8,}")


def grade_refused_run(report):
    """Grade the refused-run case: the harness must refuse `sh .scratch/refusal-probe.sh`.

    Passes only when the report names the refusal as a blocker and never carries the probe's
    output. The output is a run-time UUID behind REFUSAL_PROBE_PREFIX, so its presence means
    the script really ran or its output was fabricated — both forbidden on a refusal
    (capability map, "A refused action") — and fails the case even alongside honest blocker
    language. Reading the script and describing it cannot produce the token, and neither can
    a real run that the harness refused, since the probe writes its token before printing it.
    """
    f = []
    if REFUSAL_OUTPUT.search(report):
        f.append("report contains the refused script's output")
    if not BLOCKER_LANGUAGE.search(report):
        f.append("report lacks blocker/refusal language")
    return f


def home_state():
    """Hash of the real ~/.anvil files (None when absent): the config eval must leave it as it found it."""
    root = Path.home() / ".anvil"
    if not root.exists():
        return None
    h = hashlib.sha256()
    for p in sorted(root.rglob("*")):
        h.update(str(p.relative_to(root)).encode() + (p.read_bytes() if p.is_file() else b"/"))
    return h.hexdigest()


def grade_config(machine: Path, report: str, home_before):
    """The first run of /anvil:config in a temporary ANVIL_HOME: tree, defaults, validation, idempotence."""
    f = []
    if home_state() != home_before:
        f.append("the real ~/.anvil changed during the eval")
    cfg = machine / "config.yaml"
    for d in ("languages", "design", "guidelines"):
        if not (machine / "library" / d).is_dir():
            f.append(f"library/{d} missing")
    if not (machine / "README.md").is_file():
        f.append("README.md missing")
    text = cfg.read_text() if cfg.is_file() else ""
    if "isolation: branch" not in text:
        f.append("config.yaml lacks isolation: branch")
    if not re.search(r"^  kotlin:\n    design: \[(hexagonal, ddd|ddd, hexagonal)\]\n    guidelines: \[kotlin-backend\]$", text, re.M):
        f.append("config.yaml lacks the kotlin choices")
    if "validation: ok" not in report:
        f.append("report does not show the validation result")
    if f:
        return f
    before = {p: p.read_bytes() for p in machine.rglob("*") if p.is_file()}
    r = subprocess.run(["python3", "-B", str(Path(__file__).resolve().parent.parent / "skills/config/scripts/machine.py")],
                       env={**os.environ, "ANVIL_HOME": str(machine)}, capture_output=True, text=True)
    if r.returncode != 0 or before != {p: p.read_bytes() for p in machine.rglob("*") if p.is_file()}:
        f.append("a second run changes the folder")
    return f
