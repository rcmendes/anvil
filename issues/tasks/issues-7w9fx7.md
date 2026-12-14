---
title: Add the library validation to the helper
status: done
key: ISSUES-87
resolution: completed
type: task
priority: medium
labels:
- edge:merge
- kind:agent
links:
- type: blocks
  target: issues-wfejd6
parent: issues-9y0zt4
checkpoint:
  by: impl-87
  at: 2026-12-14T17:05:42.751615Z
  progress: check entry point done @97808ea
  next: review
repository: anvil
reporter: rodrigomendes
source_key: bedrock:machine-config:check-helper
properties:
  evidence:
    items:
    - at: 2026-12-14T17:05:42.879830+00:00
      by: impl-87
      commands:
      - python3 -m unittest discover -s tests
      commit: 97808ea
      exit_code: 0
      files:
      - skills/config/scripts/resolve.py
      - tests/test_check.py
      kind: agent
      note: no ticket checks
  orbit:
    review:
      reviewed_at: 2026-12-14T17:07:42.178365+00:00
      reviewed_by: orchestrator
      reviewed_kind: agent
      rounds: 1
      submitted_at: 2026-12-14T17:05:42.879830+00:00
      submitted_by: impl-87
      submitted_kind: agent
      verdict: approve
created_at: 2026-12-14T16:47:01.674481Z
updated_at: 2026-12-14T17:07:42.178365Z
resolved_at: 2026-12-14T17:07:42.178365Z
---

parent: US-06
kind: agent
repo: bedrock

## What to build
The helper gains a validation entry point for the *machine config*. It reports missing front matter, an `applies-to` that is neither `any` nor a list, duplicate ids, a missing required section, an entry name that escapes the folder, and an override whose target id no longer exists in the shipped *preset*. It reads only; each problem names its file and, where known, its line. A missing *machine config* is a note, not an error.

## Acceptance criteria
- [ ] Each problem listed above is reported for a fixture *library* that has it, and a sound fixture reports none
- [ ] A missing *machine config* gives a note and a clean result
- [ ] The validation changes no file
- [ ] Unit tests cover each case
