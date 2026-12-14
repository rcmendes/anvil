---
title: Run the evals on a chosen harness
status: done
key: ISSUES-101
resolution: completed
type: task
priority: medium
labels:
- edge:merge
- kind:agent
links:
- type: blocks
  target: issues-eq88ew
parent: issues-mpvc15
verification: Run one cheap case per harness and confirm the cleanup
repository: anvil
reporter: rodrigomendes
source_key: anvil:multi-harness:06-eval-harness-switch
properties:
  touches:
    paths:
    - evals
    - tests/test_eval_graders.py
created_at: 2026-12-14T21:46:32.917058Z
updated_at: 2026-12-14T21:54:23.004050Z
resolved_at: 2026-12-14T21:54:23.004050Z
---

## What to build
A **maintainer** picks claude, codex or devin and runs the existing eval cases there. The runner installs the checkout into that *harness* (Claude's plugin-dir flag, a local Codex marketplace, a local Devin plugin), invokes each skill the way that *harness* names skills, and removes what it installed, even when a case fails. Claude and Codex results come from their JSON; a Devin run is graded on its files and exit code with cost shown as unknown. Devin runs with the smart permission mode and workspace trust off, never the mode that approves everything, inside the eval's temp folder.

Parent story: US-17. Also delivers: US-18.

## Acceptance criteria
- [ ] The runner accepts claude (default), codex and devin
- [ ] After any run, including a failing one, no Anvil plugin or eval marketplace remains installed in Codex or Devin
- [ ] Devin runs use the smart permission mode, and their cost is reported as unknown, not zero
- [ ] Claude results are unchanged from before
