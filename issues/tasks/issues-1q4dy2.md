---
title: Add the ddd and hexagonal design profiles
status: done
key: ISSUES-56
resolution: completed
type: task
priority: medium
links:
- type: blocks
  target: issues-7cn4n5
parent: issues-twexeb
repository: anvil
reporter: rodrigomendes
created_at: 2026-12-11T13:17:28.061305Z
updated_at: 2026-12-11T13:34:29.509754Z
resolved_at: 2026-12-11T13:34:29.509754Z
---

Decisions are in the comment on ISSUES-39 and ADR 0003. skills/standards-review/design/ddd.md and hexagonal.md.

- ddd: rich domain model, entities and aggregates, value objects for business properties (ids, emails), domain results as sealed or typed instead of exceptions, domain kept separate from persistence and transfer models. Do not restate code-review's smell baseline (Primitive Obsession, Feature Envy).
- hexagonal: ports and adapters, dependencies point inward.
- Default severity judgement; hard only for a rule an import or dependency check proves (for example domain importing infrastructure).
- Optional per-language examples for Kotlin, TypeScript, Go and Rust.

## Acceptance criteria
- [ ] Both profiles in the shared format
- [ ] Any hard rule names the check that proves it
- [ ] Marked untested in the README until run on a planted case