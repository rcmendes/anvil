#!/usr/bin/env python3
"""Run bedrock skills for real (headless `claude -p`) on a fixture workspace and grade what they produce.

Usage: python3 evals/run.py [specify|decompose|implementer|config ...] [--budget USD] [--keep]
Costs model calls; not part of the unit-test suite.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import fixture, graders  # noqa: E402

ROOT = fixture.ROOT
TOOLS = ["Read", "Write", "Edit", "Glob", "Grep", "Skill", "Bash(git *)", "Bash(python3 *)",
         "Bash(mkdir *)", "Bash(ls *)", "Bash(cat *)", "Bash(rtk *)"]
NO_USER = ("There is no user to ask: where the skill says to ask or quiz the user, assume they approve "
           "everything as presented, and finish the whole task in this one turn.")

PROMPTS = {
    "specify": lambda: f"/bedrock:specify\n\n{fixture.SPEC_PROMPT_CONVERSATION}\n{NO_USER}",
    "decompose": lambda: f"/bedrock:decompose statement-export\n\nThe quiz answers are: granularity right, "
                         f"dependencies right, nothing to merge or split. {NO_USER}",
    "implementer": lambda: ("/bedrock:implementer\n\nBrief: ticket 01-statement-csv-endpoint (local tracker, feature "
                            "statement-export); repo path ./api; config root . (the workspace folder); base ref main; isolation worktree; verify "
                            f"`{fixture.VERIFY}`. No work tracking. {NO_USER}"),
    "config": lambda: ("/bedrock:config\n\nFirst run on this machine. Answers: isolation branch; for kotlin, "
                       f"design profiles hexagonal and ddd, guideline kotlin-backend. {NO_USER}"),
}


def claude(prompt, cwd, budget, env=None):
    r = subprocess.run(
        ["claude", "-p", prompt, "--plugin-dir", str(ROOT), "--output-format", "json",
         "--permission-mode", "acceptEdits", "--allowedTools", *TOOLS, "--max-budget-usd", str(budget)],
        cwd=cwd, env={**os.environ, **(env or {})}, capture_output=True, text=True, timeout=1500)
    try:
        return json.loads(r.stdout)
    except json.JSONDecodeError:
        return {"result": r.stdout + r.stderr, "is_error": True}


def run_case(name, budget, keep):
    d = Path(tempfile.mkdtemp(prefix=f"bedrock-eval-{name}-"))
    machine = d / "machine-config"  # the config eval never sees the real machine config
    if name != "config":
        fixture.build(d, spec=name in ("decompose",), ticket=name == "implementer")
    home_before = graders.home_state()
    out = claude(PROMPTS[name](), d, budget, {"BEDROCK_HOME": str(machine)})
    report = out.get("result", "")
    feat = d / ".scratch/statement-export"
    if name == "specify":
        spec = feat / "spec.md"
        fails = graders.grade_spec(spec.read_text()) if spec.exists() else ["spec.md not written"]
    elif name == "decompose":
        fails = graders.grade_tickets(feat, fixture.SPEC)
    elif name == "config":
        fails = graders.grade_config(machine, report, home_before)
    else:
        fails = graders.grade_implementer(d / "api", report)
    if out.get("is_error"):
        fails.insert(0, "claude run errored: " + report[:300])
    print(f"\n== {name}: {'PASS' if not fails else 'FAIL'}  (cost ${out.get('total_cost_usd', '?')}, dir {d})")
    for x in fails:
        print("  -", x)
    if name != "implementer" or fails:
        print("  final message:", re.sub(r"\s+", " ", report)[:400])
    return not fails


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cases", nargs="*", default=list(PROMPTS))
    ap.add_argument("--budget", type=float, default=3.0)
    ap.add_argument("--keep", action="store_true")
    a = ap.parse_args()
    sys.exit(0 if all([run_case(c, a.budget, a.keep) for c in a.cases]) else 1)
