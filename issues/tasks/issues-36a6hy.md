---
title: Document installing Anvil in each harness
status: done
key: ISSUES-103
resolution: completed
type: task
priority: medium
labels:
- edge:merge
- kind:agent
links:
- type: blocks
  target: issues-eq88ew
- type: blocks
  target: issues-tmvrfe
parent: issues-mpvc15
repository: anvil
reporter: rodrigomendes
source_key: anvil:multi-harness:08-readme-install
properties:
  touches:
    paths:
    - README.md
created_at: 2026-12-14T21:46:32.967335Z
updated_at: 2026-12-14T21:55:18.639761Z
resolved_at: 2026-12-14T21:55:18.639761Z
---

## What to build
An **Anvil user** finds one README install section with a block per *harness*: Anvil's install, then Pocock's skills for that *harness*. The section also gives the sandbox and approval settings each *harness* needs for git, scripts and the network, and links the capability map's list of degraded skills.

Parent story: US-04. Also delivers: US-05.

## Acceptance criteria
- [ ] The README has one install section with Claude Code, Codex and Devin blocks
- [ ] Each block gives Pocock's install steps for that harness
- [ ] Each block names the sandbox and approval settings that harness needs
- [ ] The section links the list of degraded skills
