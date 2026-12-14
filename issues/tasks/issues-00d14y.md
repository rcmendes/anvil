---
title: 'implement: use work-tracking.md when present'
status: done
key: ISSUES-34
resolution: completed
type: task
priority: medium
links:
- type: blocks
  target: issues-n428z3
- type: blocks
  target: issues-ny3r9a
parent: issues-8zc0mf
repository: anvil
reporter: rodrigomendes
source_key: bedrock:implement:work-tracking
created_at: 2026-12-10T20:45:43.328030Z
updated_at: 2026-12-10T20:52:31.663923Z
resolved_at: 2026-12-10T20:52:31.663923Z
---

## What to build
When `docs/agents/work-tracking.md` exists, `implement` uses its operations in both modes; when it doesn't, nothing changes.

## Acceptance criteria
- [ ] Ticket mode claims before work and heartbeats during it; with `isolation: worktree` the claim creates the worktree (same `.worktrees/<id>` path and `ticket/<id>` branch), otherwise git does.
- [ ] A checkpoint after each tdd cycle, committing first and recording `@<sha>`.
- [ ] An implementer that cannot proceed checkpoints a blocker, asks one question, and reports `blocked: <id>`; spec mode carries on with the rest of the frontier, surfaces open asks at every checkpoint, and does not finish while one is open. After the answer, the next implementer resumes with a takeover and clears the blocker.
- [ ] Spec mode treats stale claims as takeovers.
- [ ] Any failing work-tracking call switches work tracking off for the rest of the run, said once; the run continues on plain adapter operations.