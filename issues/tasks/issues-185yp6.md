---
title: Decompose publishes one batch with touches and ticket checks on Orbit
status: done
key: ISSUES-63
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
source_key: bedrock:bedrock-over-orbit:03-decompose-batch
created_at: 2026-12-11T18:41:00.118424Z
updated_at: 2026-12-11T18:50:13.399418Z
resolved_at: 2026-12-11T18:50:13.399418Z
---

Repo: bedrock
Kind: agent
Parent: US-04
Delivers: US-05, US-06
Blocked by: ISSUES-62 (merge)

## What to build
On Orbit, `/bedrock:decompose` builds one plan holding the *spec*'s tickets, blocking edges, edge and kind labels, each ticket's expected paths (touches) and its ticket-specific checks (Orbit's verification field), shows the dry-run result in its approval step, and applies it as one all-or-nothing batch. Source keys stay as today, so a re-run after a crash completes the batch without duplicates. Adds the optional operations publish batch, touches and ticket checks to the Orbit adapter.

## Acceptance criteria
- [ ] On a scratch Orbit Board, decompose shows a dry-run result and writes nothing before approval.
- [ ] After approval, all tickets, edges, labels, touches and checks land in one Board commit.
- [ ] A forced failure mid-plan leaves the Board unchanged; re-running the same plan completes it with no duplicates.
- [ ] On the local tracker, decompose publishes as before.
