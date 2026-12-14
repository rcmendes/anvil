---
title: Update decompose to read stories from the spec and highlight tickets
status: done
key: ISSUES-42
resolution: completed
type: task
priority: medium
links:
- type: blocks
  target: issues-34v86e
parent: issues-46c0vz
repository: anvil
reporter: rodrigomendes
created_at: 2026-12-11T12:51:21.960663Z
updated_at: 2026-12-11T12:55:33.636501Z
resolved_at: 2026-12-11T12:55:33.636501Z
---

Update skills/decompose/SKILL.md for inline stories.

- Read stories by `US-NN` heading from the spec; no stories/ folder listing.
- Keep parent, delivers and the story coverage check working against ids.
- Ticket bodies carry the same highlighting as their story and get the same advisory glossary check, using the reference file in skills/specify/. Ticket titles stay plain text.

## Acceptance criteria
- [ ] decompose works on a single-file spec
- [ ] A ticket body carries the highlighting of its story
- [ ] An undefined term a ticket introduces is reported without blocking