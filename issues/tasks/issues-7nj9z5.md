---
title: Remove the spec-view skill
status: done
key: ISSUES-43
resolution: completed
type: task
priority: medium
links:
- type: blocks
  target: issues-61fjrr
- type: blocks
  target: issues-r62dj8
parent: issues-46c0vz
repository: anvil
reporter: rodrigomendes
created_at: 2026-12-11T12:51:22.083420Z
updated_at: 2026-12-11T12:56:01.475928Z
resolved_at: 2026-12-11T12:56:01.475928Z
---

spec-view only reassembles a split spec, so it goes.

- Delete skills/spec-view/.
- Remove it from the README skills table, the local tracker doc and every skill that references it (decompose reads the spec directly).
- Remove the generated spec.full.md mention.

## Acceptance criteria
- [ ] No file in the repo references spec-view or spec.full.md
- [ ] The README skills table lists seven skills