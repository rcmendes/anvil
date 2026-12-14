---
title: Make user-only skills user-only in Codex and Devin
status: done
key: ISSUES-98
resolution: completed
type: task
priority: medium
labels:
- kind:agent
links:
- type: after
  target: issues-tmvrfe
parent: issues-mpvc15
repository: anvil
reporter: rodrigomendes
source_key: anvil:multi-harness:03-user-only-flags
properties:
  touches:
    paths:
    - skills
    - tests/test_skills.py
created_at: 2026-12-14T21:46:32.839482Z
updated_at: 2026-12-14T21:51:45.894883Z
resolved_at: 2026-12-14T21:51:45.894883Z
---

## What to build
A **Codex user** or **Devin user** starts a user-only skill only by naming it. Each user-only skill keeps Claude's flag and gains Devin's user-only trigger in its frontmatter and a Codex sidecar that turns implicit invocation off. Model-invocable skills (boot, doctor, implementer) carry none of the three, as ADR 0004 requires. The *verify command* fails when a flag is missing or misplaced.

Parent story: US-06. Also delivers: US-07, US-21.

## Acceptance criteria
- [ ] Every user-only skill has Claude's flag, Devin's user-only trigger and a Codex sidecar with implicit invocation off
- [ ] No model-invocable skill has any of the three
- [ ] A structural test fails when any of these is missing or misplaced
