---
title: Eval setup-project's instruction files
status: done
key: ISSUES-102
resolution: completed
type: task
priority: medium
labels:
- edge:merge
- kind:agent
links:
- type: blocks
  target: issues-79rm78
- type: blocks
  target: issues-wapjjn
parent: issues-mpvc15
repository: anvil
reporter: rodrigomendes
source_key: anvil:multi-harness:07-setup-project-eval
properties:
  touches:
    paths:
    - evals
created_at: 2026-12-14T21:46:32.939213Z
updated_at: 2026-12-14T21:56:40.029481Z
resolved_at: 2026-12-14T21:56:40.029481Z
---

## What to build
A **maintainer** proves the instruction-file behaviour in each *harness*. A new eval case runs setup-project on a fixture that has a CLAUDE.md, and grades the files on disk: the block in AGENTS.md, one pointer line and no block in CLAUDE.md, and nothing changed by a second run.

Parent story: US-22.

## Acceptance criteria
- [ ] The new case is listed by the runner and runs on every harness
- [ ] Its grader fails when the block is in CLAUDE.md, when the pointer is missing, or when a second run changes either file
- [ ] Grader unit tests cover the pass and each failure
