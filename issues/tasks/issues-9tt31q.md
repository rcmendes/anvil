---
title: Add the Go standards preset
status: done
key: ISSUES-54
resolution: completed
type: task
priority: medium
links:
- type: blocks
  target: issues-7cn4n5
parent: issues-twexeb
repository: anvil
reporter: rodrigomendes
created_at: 2026-12-11T13:17:27.741767Z
updated_at: 2026-12-11T13:34:29.285465Z
resolved_at: 2026-12-11T13:34:29.285465Z
---

Decisions are in the comment on ISSUES-39 and ADR 0003. skills/standards-review/presets/go.md in the format from the format ticket. Content: draft from Effective Go and the Go Code Review Comments; put the source on every rule; leave out what gofmt and go vet enforce; the owner reviews before it ships.

## Acceptance criteria
- [ ] Every rule has an id, why and severity
- [ ] Nothing a standard tool enforces is included
- [ ] Owner has reviewed it
- [ ] Marked untested in the README until run on a planted case