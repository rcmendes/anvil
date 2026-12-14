---
title: Non-issue blockers use Orbit's external-blocker field
status: done
key: ISSUES-67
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
source_key: bedrock:bedrock-over-orbit:07-external-blocker
created_at: 2026-12-11T18:41:01.887943Z
updated_at: 2026-12-11T18:49:19.689369Z
resolved_at: 2026-12-11T18:49:19.689369Z
---

Repo: bedrock
Kind: agent
Parent: US-14
Blocked by: ISSUES-62 (merge)

## What to build
On Orbit, the adapter's blocked status for a blocker that is not another issue records the reason in Orbit's external-blocker field instead of deferring and commenting, and clearing the field returns the issue to the ready list.

## Acceptance criteria
- [ ] A non-issue blocker is stored in the external-blocker field and the issue is absent from `orbit ready`.
- [ ] Clearing it returns the issue to `orbit ready`.
- [ ] Other adapters' blocked behaviour is unchanged.
