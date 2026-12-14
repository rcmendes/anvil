---
title: Verify standards-review on planted violations and document it
status: done
key: ISSUES-58
resolution: completed
type: task
priority: medium
links:
- type: blocks
  target: issues-41cra7
- type: blocks
  target: issues-vxrpwk
- type: blocks
  target: issues-rek5em
- type: blocks
  target: issues-9tt31q
- type: blocks
  target: issues-e0jq1k
- type: blocks
  target: issues-1q4dy2
- type: blocks
  target: issues-m6jd4w
parent: issues-twexeb
repository: anvil
reporter: rodrigomendes
created_at: 2026-12-11T13:17:28.320799Z
updated_at: 2026-12-11T13:39:26.577682Z
resolved_at: 2026-12-11T13:39:26.577682Z
---

Decisions are in the comment on ISSUES-39 and ADR 0003. Verification replaces tests.

- Scratch repo per language and per design profile with known planted violations (for example an anemic model under ddd, a domain import of infrastructure under hexagonal, a broken rule in each language).
- The PR lists which plants were found, missed, and which combinations were never tried.
- README: add the skill to the skills table, mark presets and profiles that were not run on a planted case as untested.

## Acceptance criteria
- [ ] Found, missed and untried plants listed in the PR
- [ ] README lists the skill and marks untested presets and profiles