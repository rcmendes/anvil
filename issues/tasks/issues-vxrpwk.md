---
title: Add the Kotlin standards preset
status: done
key: ISSUES-52
resolution: completed
type: task
priority: medium
links:
- type: blocks
  target: issues-7cn4n5
parent: issues-twexeb
repository: anvil
reporter: rodrigomendes
created_at: 2026-12-11T13:17:27.494705Z
updated_at: 2026-12-11T13:34:29.059917Z
resolved_at: 2026-12-11T13:34:29.059917Z
---

Decisions are in the comments on ISSUES-39 and ADR 0003. skills/standards-review/presets/kotlin.md in the format from the format ticket. Draft from official documentation only: the Kotlin coding conventions and the Kotlin API guidelines on kotlinlang.org, and the language docs for features the rules rely on (value classes, sealed classes). Put the source on every rule; leave out what ktlint or detekt defaults enforce. Design-level rules (value objects, sealed results, hexagonal layering) belong in the ddd and hexagonal profiles, not here.

## Acceptance criteria
- [ ] Every rule has an id, why, severity and a cited source
- [ ] Nothing a standard tool enforces is included
- [ ] Owner has reviewed it
- [ ] Marked untested in the README until run on a planted case