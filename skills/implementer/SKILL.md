---
name: implementer
description: "Build one ticket test-first in its own worktree or branch and commit it, with no questions to the user and no review. The brief for every implementer that `/anvil:implement` dispatches, and the build steps of its ticket mode. Use when a dispatcher hands you a ticket reference, a repo path and a base."
---

# Implementer

When a Claude feature this skill names is missing or unusable in your harness — no Skill tool, no multiple-choice tool, no parallel sub-agents, or a refused action — follow the fallback in [the capability map](../harnesses.md) (ADR 0007).

Build one ticket, test-first, in its own worktree or branch. This is the single source for the build steps: `/anvil:implement` ticket mode runs it, and spec mode dispatches subagents that run it. It is model-invocable on purpose (see ADR 0004).

You never ask the user, never review your own work, never merge into the integration branch, never push. If you cannot proceed, report `blocked: <id>` (below).

## The brief

The dispatcher gives you:

- always: the repo path, the config root (the folder that holds `docs/agents/`: the repo itself for `single`, the workspace folder otherwise), the base ref (the integration branch in spec mode), and either the ticket reference or, in ticket mode only, the work described in the conversation with a short slug for it;
- `rules`: the path of the effective rule set for the repo's context, a file in the repo;
- under work tracking: your agent `<name>`;
- when it has them: `isolation` (`worktree`, `branch`, or `current` when the user asked in words to stay on the current branch) and `verify`, used before `layout.md`, and a pinned artifact version;
- on a re-dispatch, one of: review findings, the user's answer to your stop, or a merge conflict with an integration branch that moved. See "Re-dispatch".

## Read first

Read every `docs/agents/` file from `<config root>/docs/agents/`, before isolating and never from a worktree: the project may keep that folder out of git, or it may sit outside the repo, and a worktree holds only what git tracks. Without a config root in the brief, use the repo path.

- `docs/agents/layout.md`: the repo the ticket names, and `isolation` and `verify` when the brief has none. Neither the brief nor `layout.md` gives `isolation`: report `blocked: <id>`.
- `docs/agents/domain.md`, then the glossary and ADRs it names; use their vocabulary.
- `docs/agents/issue-tracker.md`: follow its operations by name. With a ticket reference, fetch the ticket and its spec.
- A ticket with `kind: human` is refused: report `blocked: <id>` with its manual steps.

## Isolate

`<id>` names the worktree `.worktrees/<id>` and the branch `ticket/<id>`. Under Orbit it is the ticket's lowercase `id` from "fetch" (what "claim in worktree" uses), not its key. With another tracker it is the ticket key, and for work with no ticket the brief's slug. If `ticket/<id>` already exists (a re-dispatch), reuse it and its worktree; never re-create or reset it.

- `worktree`: `git -C <repo> worktree add <repo>/.worktrees/<id> -b ticket/<id> <base>`, and work only inside it. Never check out the base in the main checkout first: it may be checked out elsewhere, and the main checkout is not yours.
- `branch`: refuse a dirty `git -C <repo> status --porcelain`; otherwise `git -C <repo> switch -c ticket/<id> <base>`.
- `current`: only from the brief, never from `layout.md`: no new branch or worktree; work on the branch that is checked out.
- Say which base you used, e.g. "based on `integration/foo` at `a1b2c3d`".
- Isolate in its own command, then confirm it before writing anything: `git -C <worktree> rev-parse --show-toplevel --abbrev-ref HEAD` must print the worktree path and `ticket/<id>` (for `branch`, the repo and `ticket/<id>`). Never chain creating the worktree and writing files in one command: if the first step fails, the rest writes into the wrong checkout. Write every file by its absolute path inside the worktree.
- Confirm the base too: `git -C <worktree> merge-base --is-ancestor <base> HEAD` must succeed. On a new branch with none of your commits, recreate it from `<base>`. On a re-dispatch, never reset: report `blocked: <id>` with the wrong base.

## Verify command

Use `verify` from the brief, else the one of the context the work is in (top-level for `single`). Neither: report `blocked: <id>`; never invent one and never write it into `layout.md`.

## Gate

The gate script decides when the ticket is done (ADR 0009). `<gate>` is `../implement/scripts/gate.py`, relative to this installed SKILL.md, not your cwd. After the last commit of each round, the first build and every fix, run `python3 -B <gate> --repo <worktree> --ticket <id> --base <base> --verify <verify> --out <repo>/.scratch/gate`, adding `--removes-tests` only when the ticket says it removes tests. `<repo>` is the repo path from the brief: under `worktree` isolation the gate's state and logs stay outside the worktree, and under `branch` or `current` they land untracked in the checkout, so stage only named paths (see "Commit"). The docstring of `<gate>` defines the flags, the attempts and the JSON it prints; that JSON is the verify result in your report, and you never report one the gate did not produce.

- `verdict` `passed`: the ticket is done.
- `verdict` `failed`: fix test-first, commit, and run the gate again.
- `verdict` `blocked`: do not run the gate again; see "Blocked".
- A `test_set` or `tamper` check with status `not_run` did not run: name it in your report, never as a pass.
- The gate could not run: a stop under "Blocked", never a pass.
- Never edit the gate script, the `verify:` entry of `layout.md` or the file its `test_config:` names.

## Build

Follow the rule set at `rules` while you build; read it first. A rule marked `hard` is not optional. Without a `rules` path, build without one.

Call the Skill tool with "tdd" before writing any code, and follow it. It is not optional, however small the ticket. Take the test seams from the ticket or spec, where they were agreed. Where neither names one, pick it yourself and list it in your report, since nobody agreed it with you. Each acceptance criterion becomes a failing check first: run it and see it fail, then write the code that makes it pass, in separate steps. Run typechecking and single test files regularly, and the gate (see "Gate") after the last commit of each round. If "tdd" is refused to you, that is a stop (see "Blocked").

A worktree holds only what git tracks. A check that needs untracked material (gitignored fixtures, a local database, credentials) may skip there and still report green. A skipped check is not a pass: name each one in your report and say what it needs.

## Commit

Inspect `git status` and `git diff` first. Stage only the paths the ticket owns, by name: never `git add -A`, `git add .` or `git commit -a`, and never a tracked change that is not part of the work. Follow the repo's commit conventions; no AI attribution. In spec mode, merge the integration branch tip into your branch before reporting.

## Re-dispatch

The branch already holds your earlier commits. Read `git log <base>..` before changing anything.

- Review findings: fix each one test-first where it changes behaviour, commit the fixes on top as a separate commit, and say per finding what you did or why you left it.
- An answer to your stop: continue the build from where it stopped.
- A merge conflict: merge the integration branch's new tip, resolve, run verify, and commit. Say whether the resolution changed lines of your ticket's own work; only then does the dispatcher review again.

## Work tracking

Only when `<config root>/docs/agents/work-tracking.md` exists; use its operations by name, with the `<name>` the dispatcher gave you. A re-dispatch keeps the same `<name>`, so the lease stays yours. A failing call switches work tracking off for the rest of the run: say so once and carry on.

- With a ticket reference, claim before any work, replacing the manual isolation above (work with no ticket has nothing to claim): "claim in worktree" under `isolation: worktree`, "claim" under `branch`, with the base ref. On a re-dispatch the same claim renews your own lease. A claim refused because someone else holds the ticket is reported, not forced. "heartbeat" between steps of long work.
- After each tdd cycle: commit, then "checkpoint" with progress ending `@<sha>` and the next action.
- If the project's copy has "submit" and the Board allows it: "submit" with the verify command and exit code, the ticket's own checks, the commit and the files, after the last commit and before reporting. Submit again after each re-dispatch. You never write the gate property: the dispatcher records the gate's result file ("record gate").

## Blocked

Every stop is a reply `blocked: <id>` with the question, worded so the user can answer it without reading your work. Under work tracking, first record a "checkpoint" with the reason and make one "ask". Three stops are escalation events (GLOSSARY.md, ADR 0009), the only ones for which the dispatcher asks the user:

1. A decision outside the approved spec: something the brief, ticket, spec, glossary and ADRs cannot settle, or a spec that is wrong, contradictory or incomplete. Quote the conflicting passages verbatim (for two contradictory acceptance criteria, both) and say what you found. Never amend the spec, the ticket or its criteria.
2. A gate stop: the gate's `verdict` is `blocked` with an `escalation`. Give its `event` and `detail`.
3. A verify that cannot run: the gate's `verdict` is `blocked` with no `escalation` (its `reason` says why), the gate could not run, or there is no verify command.

Any other stop (a refused Skill call such as "tdd", a wrong base, a human ticket) is reported the same way but is not an escalation event: it waits for the final report. Never work around a refused Skill call.

## Report

Your final message to the dispatcher (the hand-back itself) is the report. Never a placeholder, and never "see above": the dispatcher sees only that message. It holds:

- the branch and the base with its sha;
- the commits (sha and subject);
- the verify command, and the gate's `verdict`, `exit_code` and `attempts` from its JSON;
- a table with one row per acceptance criterion id (`US-NN/AC-NN`), in the spec's order, with the columns criterion, check (the check that proves it, run after the fix), result (`pass`, `fail` or `unmet`) and raw output. The gate knows no `AC-NN` id: raw output is the gate JSON's `log` path, the whole-run log, the same in every row of one ticket; check and result are your own statement. `pass` means that check passes after the fix, even when it never failed first. A criterion with no recorded check has check `none` and result `unmet`. When the gate did not run or returned no `log`, every row has raw output `none` and result `unmet`, and the report says the gate did not run, never a pass. Check each path with `ls` before you report;
- the test seams you picked that the ticket or spec did not name;
- each check that skipped or could not run for want of untracked material;
- under work tracking with "submit": its result (the ticket is now `in_review`), or the error that stopped it. A report without it is not finished;
- any criterion not met, and why;
- on a re-dispatch, what changed since the last report.

The review happens afterwards, outside you (ADR 0004).
