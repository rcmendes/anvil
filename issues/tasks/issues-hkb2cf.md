---
title: Run the release gate on all three harnesses
status: ready
key: ISSUES-104
type: task
priority: medium
labels:
- edge:merge
- kind:human
links:
- type: blocks
  target: issues-tmvrfe
- type: blocks
  target: issues-41wdnr
- type: blocks
  target: issues-bm11cj
- type: blocks
  target: issues-wapjjn
- type: blocks
  target: issues-ygwrch
- type: blocks
  target: issues-36a6hy
parent: issues-mpvc15
repository: anvil
reporter: rodrigomendes
source_key: anvil:multi-harness:09-release-gate
created_at: 2026-12-14T21:46:32.988829Z
updated_at: 2026-12-14T21:46:33.015505Z
---

## What to build
A **maintainer** proves the release on every *harness* before tagging. Human, because it needs the maintainer's paid accounts for all three *harnesses* and a judgement on which failures are marked degraded.

- [ ] Sign in to the Claude, Codex and Devin CLIs
- [ ] Run every eval case on each harness; rerun each failing case once
- [ ] For each case still failing: fix it, or mark it degraded for that harness in the capability map in a reviewed change
- [ ] Install Anvil in Devin from GitHub and confirm the installed copy keeps the sibling folders
- [ ] Confirm the Claude Code results match the previous release

Parent story: US-19. Also delivers: US-03.

## Acceptance criteria
- [ ] Every eval case passes on all three harnesses, or is marked degraded for that harness in a reviewed change
- [ ] A GitHub install in Devin keeps the sibling folders
- [ ] Claude Code results match the previous release
