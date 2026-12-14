---
title: Update ship to find tickets by story id
status: done
key: ISSUES-47
resolution: completed
type: task
priority: medium
links:
- type: blocks
  target: issues-34v86e
parent: issues-46c0vz
repository: anvil
reporter: rodrigomendes
created_at: 2026-12-11T12:51:22.593066Z
updated_at: 2026-12-11T12:55:34.088031Z
resolved_at: 2026-12-11T12:55:34.088031Z
---

skills/ship/SKILL.md (line 32) follows story links to find tickets. With no story links, find tickets by their `parent` and `delivers` story ids instead.

PR body formatting stays out of scope.

## Acceptance criteria
- [ ] ship finds a spec's tickets on the local tracker and on GitHub without story links
- [ ] ship's text mentions no story files or story issues