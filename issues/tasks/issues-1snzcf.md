---
title: Spec mode orders the frontier by critical path and reports from the rollup
status: done
key: ISSUES-64
resolution: completed
type: task
priority: medium
labels:
- edge:merge
- kind:agent
links:
- type: blocks
  target: issues-w1dfr6
parent: issues-zeppha
repository: anvil
reporter: rodrigomendes
source_key: bedrock:bedrock-over-orbit:04-spec-mode-order-rollup
created_at: 2026-12-11T18:41:00.550487Z
updated_at: 2026-12-11T18:49:38.965750Z
resolved_at: 2026-12-11T18:49:38.965750Z
---

Repo: bedrock
Kind: agent
Parent: US-07
Delivers: US-11
Blocked by: ISSUES-62 (merge)

## What to build
On Orbit, *spec mode* reads the *frontier* so that tickets unblocking the longest dependency chain are dispatched first, and builds every status report from the tracker's rollup of the *spec* (done, open, blocked, per-status counts) instead of counting by hand. Adds the optional operations frontier order and spec rollup to the Orbit adapter.

## Acceptance criteria
- [ ] On a scratch Board with two chains of different length, *spec mode* dispatches the ticket heading the longer chain first.
- [ ] Status reports show the counts from the rollup.
- [ ] On the local tracker, *spec mode* reads the *frontier* and reports as before.
