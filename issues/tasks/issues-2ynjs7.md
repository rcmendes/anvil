---
title: Setup offers opt-in review policy rules on Orbit
status: done
key: ISSUES-68
resolution: completed
type: task
priority: medium
labels:
- edge:merge
- kind:agent
links:
- type: blocks
  target: issues-vdqq40
parent: issues-zeppha
repository: anvil
reporter: rodrigomendes
source_key: bedrock:bedrock-over-orbit:08-policy-rules
created_at: 2026-12-11T18:41:02.301362Z
updated_at: 2026-12-11T18:58:29.902676Z
resolved_at: 2026-12-11T18:58:29.902676Z
---

Repo: bedrock
Kind: agent
Parent: US-15
Blocked by: ISSUES-65 (merge)

## What to build
When *work tracking* is accepted on Orbit, `/bedrock:setup` asks once whether to add Board policy rules: the reviewer differs from the author, evidence is required before approval, and a cap on review attempts escalates to a person. On yes it shows the config diff and writes it; on no it writes nothing.

## Acceptance criteria
- [ ] The question appears only after *work tracking* is accepted on Orbit.
- [ ] On yes the rules are written to the Board config after the diff is shown; on no nothing changes.
- [ ] With the rules on, a self-review and an approval without evidence are refused by the Board.
