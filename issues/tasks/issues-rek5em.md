---
title: Add the TypeScript standards preset
status: done
key: ISSUES-53
resolution: completed
type: task
priority: medium
links:
- type: blocks
  target: issues-7cn4n5
parent: issues-twexeb
repository: anvil
reporter: rodrigomendes
created_at: 2026-12-11T13:17:27.617008Z
updated_at: 2026-12-11T13:34:29.171917Z
resolved_at: 2026-12-11T13:34:29.171917Z
---

Decisions are in the comments on ISSUES-39 and ADR 0003. skills/standards-review/presets/typescript.md in the format from the format ticket. Draft from official documentation only: the TypeScript Handbook and TSConfig reference on typescriptlang.org, and the typescript-eslint rule docs. TypeScript has no official style guide, so this preset will be thinner than the others; say that in the file, cite a source on every rule, and leave out what the compiler (strict mode) or typescript-eslint recommended already enforces. Design-level rules (branded value types, hexagonal layering) belong in the ddd and hexagonal profiles, where a community pattern is labelled as one.

## Acceptance criteria
- [ ] Every rule has an id, why, severity and a cited source
- [ ] Nothing a standard tool enforces is included
- [ ] Owner has reviewed it
- [ ] Marked untested in the README until run on a planted case