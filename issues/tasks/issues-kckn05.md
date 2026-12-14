---
title: Ship records delivery; grill and specify link artifacts to the spec
status: done
key: ISSUES-66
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
source_key: bedrock:bedrock-over-orbit:06-delivery-and-artifacts
created_at: 2026-12-11T18:41:01.521933Z
updated_at: 2026-12-11T18:49:34.493243Z
resolved_at: 2026-12-11T18:49:34.493243Z
---

Repo: bedrock
Kind: agent
Parent: US-12
Delivers: US-13
Blocked by: ISSUES-62 (merge)

## What to build
On Orbit, `/bedrock:ship` records each repo's branch and PR address as a property on every ticket in that repo and on the *spec*, one property per repo. ADRs, research notes and prototypes produced while grilling or specifying are linked from the *spec* once it exists (grill links only when given an existing *spec*). Adds delivery record and artifact link to the Orbit adapter.

## Acceptance criteria
- [ ] After ship on a scratch Board, each ticket and the *spec* carry a delivery property per repo with branch and PR address.
- [ ] An ADR written during specify appears as an adr link on the *spec*.
- [ ] On the local tracker, ship and specify behave as before.
