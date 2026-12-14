---
title: Add the Standards section to setup and a boot check
status: done
key: ISSUES-57
resolution: completed
type: task
priority: medium
links:
- type: blocks
  target: issues-7cn4n5
parent: issues-twexeb
repository: anvil
reporter: rodrigomendes
created_at: 2026-12-11T13:17:28.195233Z
updated_at: 2026-12-11T13:34:29.624049Z
resolved_at: 2026-12-11T13:34:29.624049Z
---

Decisions are in the comment on ISSUES-39 and ADR 0003. Update skills/setup/SKILL.md and skills/boot/SKILL.md.

- One Standards section with three questions in order: languages (detected from the repo, presets accepted by default), design profile (none, ddd, hexagonal or a custom path; recommend only on evidence such as domain/, ports/ or adapters/ folders; ask per repo in multi-repo; give a one-line explanation per profile), custom standards paths.
- Write the `standards` and `design` keys to layout.md.
- boot reports a referenced standards or design file that does not exist.

## Acceptance criteria
- [ ] A setup run writes the keys; answering none writes no design key
- [ ] boot flags a missing referenced file
- [ ] Setup stays short: the Standards section is one section