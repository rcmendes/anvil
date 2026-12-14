---
title: Convention for optional, capability-gated tracker operations
status: done
key: ISSUES-62
resolution: completed
type: task
priority: medium
labels:
- kind:agent
parent: issues-zeppha
repository: anvil
reporter: rodrigomendes
source_key: bedrock:bedrock-over-orbit:02-optional-operations
created_at: 2026-12-11T18:40:59.955258Z
updated_at: 2026-12-11T18:47:34.799523Z
resolved_at: 2026-12-11T18:47:34.799523Z
---

Repo: bedrock
Kind: agent
Parent: US-03

## What to build
Prefactoring for the Orbit features. Define how an adapter declares an optional operation and the Orbit capability it needs, and the rule every skill follows: use an optional operation only when the project's copy of the adapter has it and `orbit capabilities --json` lists the capability; otherwise behave exactly as today. Setup copies optional operations like the others, and its re-run refresh picks them up.

## Acceptance criteria
- [ ] The tracker adapters' README defines optional operations, the capability declaration and the skill-side rule in one place.
- [ ] The Orbit adapter has an empty section ready for optional operations, and setup copies it.
- [ ] No skill's behaviour changes on any tracker (local-tracker run unchanged).
