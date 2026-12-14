---
title: Update the local tracker for single-file specs
status: done
key: ISSUES-44
resolution: completed
type: task
priority: medium
links:
- type: blocks
  target: issues-34v86e
parent: issues-46c0vz
repository: anvil
reporter: rodrigomendes
created_at: 2026-12-11T12:51:22.210760Z
updated_at: 2026-12-11T12:55:33.752649Z
resolved_at: 2026-12-11T12:55:33.752649Z
---

Update skills/setup/trackers/local.md.

- Layout: `.scratch/<feature>/spec.md` and `issues/`; no stories/ folder.
- README table: rows for tickets only, with a story id column or the parent id.
- Ticket front matter keeps `parent` and `delivers` as `US-NN` ids that point at headings in spec.md.
- Ticket template body passes Markdown through untouched.

## Acceptance criteria
- [ ] local.md describes no stories/ folder or story front matter
- [ ] A scratch run of specify then decompose on the local tracker produces spec.md and issues/ only