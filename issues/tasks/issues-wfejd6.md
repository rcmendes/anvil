---
title: Build the resolver that merges rules into one effective set
status: done
key: ISSUES-86
resolution: completed
type: task
priority: medium
labels:
- edge:merge
- kind:agent
links:
- type: blocks
  target: issues-5h7qjq
parent: issues-9y0zt4
checkpoint:
  by: impl-86
  at: 2026-12-14T17:03:30.008545Z
  progress: review findings fixed @bf3bbc3
  next: await review
repository: anvil
reporter: rodrigomendes
source_key: bedrock:machine-config:resolver-helper
properties:
  evidence:
    items:
    - at: 2026-12-14T17:02:03.540487+00:00
      by: impl-86
      commands:
      - python3 -m unittest discover -s tests
      commit: '6166268'
      exit_code: 0
      files:
      - skills/config/scripts/resolve.py
      - tests/test_resolver.py
      kind: agent
      note: no ticket checks
    - at: 2026-12-14T17:03:30.125460+00:00
      by: impl-86
      commands:
      - python3 -m unittest discover -s tests=0
      commit: bf3bbc3
      files:
      - skills/config/scripts/resolve.py
      - tests/test_resolver.py
      kind: agent
  orbit:
    review:
      reviewed_at: 2026-12-14T17:04:25.982753+00:00
      reviewed_by: orchestrator
      reviewed_kind: agent
      rounds: 2
      submitted_at: 2026-12-14T17:03:30.125460+00:00
      submitted_by: impl-86
      submitted_kind: agent
      verdict: approve
created_at: 2026-12-14T16:47:01.302425Z
updated_at: 2026-12-14T17:04:25.982753Z
resolved_at: 2026-12-14T17:04:25.982753Z
---

parent: US-16
delivers: [US-05]
kind: agent
repo: bedrock

## What to build
A dependency-free helper builds the effective set of *rules* of one context and writes it inside the repo. It merges the shipped *preset*, the developer's *library* and the project's own *standards files* by id, in that order: the same id replaces, a new id adds, `off` drops a *rule* and needs a reason. It keeps only entries whose `applies-to` is `any` or names a language of the context, adds the chosen *guidelines*, and reports each source used and each named entry that is missing on the machine. The same inputs give the same file.

## Acceptance criteria
- [ ] A *library* file with one replaced *rule*, one `off` with a reason and one added *rule* resolves to the shipped *rules* with exactly those three changes
- [ ] An `off` without a reason is rejected with a message naming the *rule*
- [ ] An entry named by the project but absent from the machine is skipped and reported
- [ ] Two runs on the same inputs give byte-identical output
- [ ] Unit tests on fixture folders cover each case above
