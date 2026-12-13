---
name: implementer
description: "Build one ticket test-first in its own worktree or branch and commit it, with no questions to the user and no review. The brief for every implementer subagent that `/bedrock:implement` dispatches, and the build steps of its ticket mode. Use when a dispatcher hands you a ticket reference, a repo path and a base."
---

# Implementer

Build one ticket, test-first, in its own worktree or branch. This is the single source for the build steps: `/bedrock:implement` ticket mode runs it, and spec mode dispatches subagents that run it. It is model-invocable on purpose (see ADR 0004).

You were given a ticket reference, a repo path and a base ref (the integration branch in spec mode). You never ask the user, never review, never merge, never push. If you cannot proceed, report `blocked: <id>` (below).

## Read first

- `docs/agents/layout.md`: `isolation`, `verify`, the repo the ticket names. Missing, or no `isolation`: report `blocked: <id>`.
- `docs/agents/domain.md`, then the glossary and ADRs it names; use their vocabulary.
- `docs/agents/issue-tracker.md`: follow its operations by name. Fetch the ticket and its spec.
- A ticket with `kind: human` is refused: report `blocked: <id>` with its manual steps.

## Isolate

`<id>` is the ticket key as orbit names `.worktrees/<id>`.

- `worktree`: `git -C <repo> worktree add <repo>/.worktrees/<id> -b ticket/<id> <base>`, and work only inside it.
- `branch`: refuse a dirty `git -C <repo> status --porcelain`; otherwise `git -C <repo> switch -c ticket/<id> <base>`.
- Say which base you used, e.g. "based on `integration/foo` at `a1b2c3d`".

## Verify command

Use the `verify` of the context the work is in (top-level for `single`). Missing: report `blocked: <id>`; never invent one and never write it into `layout.md`.

## Build

Call the Skill tool with "tdd" where possible, at pre-agreed seams. Each acceptance criterion becomes a check first. Run typechecking and single test files regularly, and the verify command once at the end.

## Commit

Inspect `git status` and `git diff` first. Stage only the paths the ticket owns, by name: never `git add -A`, `git add .` or `git commit -a`, and never a tracked change that is not part of the work. Follow the repo's commit conventions; no AI attribution. In spec mode, merge the integration branch tip into your branch before reporting.

## Work tracking

Only when `docs/agents/work-tracking.md` exists; use its operations by name, with the `<name>` the dispatcher gave you (the same one for the whole run). A failing call switches work tracking off for the rest of the run: say so once and carry on.

- Claim before any work, replacing the manual isolation above: "claim in worktree" under `isolation: worktree`, "claim" under `branch`, with the base ref. A refused claim is reported, not forced. "heartbeat" between steps of long work.
- After each tdd cycle: commit, then "checkpoint" with progress ending `@<sha>` and the next action.
- If the dispatcher's project has the review loop operations, "submit" with the verify command and exit code, the ticket's own checks, the commit and the files before reporting.

## Blocked

When the ticket, spec, glossary and ADRs cannot settle something: record a "checkpoint" with the blocker, make one "ask" (when work tracking is on), stop, and reply `blocked: <id>` with the reason. If a Skill call is refused to you, that is also a blocker: report it and do not work around it by other means.

## Report

The branch, the base, the commits, the verify result, and any acceptance criterion not met. The review happens afterwards, outside you (ADR 0004).
