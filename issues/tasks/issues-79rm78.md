---
title: Write the Agent skills block to AGENTS.md
status: done
key: ISSUES-99
resolution: completed
type: task
priority: medium
labels:
- kind:agent
parent: issues-mpvc15
repository: anvil
reporter: rodrigomendes
source_key: anvil:multi-harness:04-agents-md
properties:
  touches:
    paths:
    - skills/setup-project
    - tests
created_at: 2026-12-14T21:46:32.866748Z
updated_at: 2026-12-14T21:51:46.022221Z
resolved_at: 2026-12-14T21:51:46.022221Z
---

## What to build
An **Anvil user** runs setup-project and every *harness* reads the project's instructions. setup-project always writes its Agent skills block to AGENTS.md. When CLAUDE.md exists it gets one pointer line to AGENTS.md, not a copy of the block. A re-run on a project whose block sits in CLAUDE.md moves it to AGENTS.md and leaves the pointer, and a second re-run changes nothing.

Parent story: US-14. Also delivers: US-15.

## Acceptance criteria
- [ ] setup-project names AGENTS.md as the block's only home, and CLAUDE.md as the home of a one-line pointer when it exists
- [ ] It describes moving an existing CLAUDE.md block and is idempotent on re-run
- [ ] A structural test fails if setup-project goes back to writing the block into CLAUDE.md
