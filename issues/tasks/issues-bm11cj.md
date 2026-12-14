---
title: Report missing Pocock skills in doctor
status: done
key: ISSUES-100
resolution: completed
type: task
priority: medium
labels:
- kind:agent
parent: issues-mpvc15
repository: anvil
reporter: rodrigomendes
source_key: anvil:multi-harness:05-doctor-pocock-note
properties:
  touches:
    paths:
    - skills/doctor
created_at: 2026-12-14T21:46:32.892979Z
updated_at: 2026-12-14T21:51:26.258382Z
resolved_at: 2026-12-14T21:51:26.258382Z
---

## What to build
An **Anvil user** runs doctor and learns which of Pocock's skills (grilling, tdd, domain-modeling, code-review) the *harness* has not loaded, as notes, before a skill fails halfway. The step is the model's, after the script, so it works in every *harness*. The script and the exit status do not change, and doctor stays the only validator (ADR 0006).

Parent story: US-16.

## Acceptance criteria
- [ ] Doctor's SKILL.md has a model step that lists each unloaded Pocock skill as a note
- [ ] The doctor script and its exit status are unchanged; existing doctor tests pass
