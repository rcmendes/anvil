---
title: Make standards-review use the resolver
status: done
key: ISSUES-92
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
  by: impl-92
  at: 2026-12-14T17:10:12.914320Z
  progress: review findings fixed @27bbe9d
  next: review
repository: anvil
reporter: rodrigomendes
source_key: bedrock:machine-config:standards-review-resolver
properties:
  evidence:
    items:
    - at: 2026-12-14T17:05:46.977120+00:00
      by: impl-92
      commands:
      - python3 -m unittest discover -s tests
      commit: ee4105b
      exit_code: 0
      files:
      - skills/standards-review/SKILL.md
      - tests/test_standards_review.py
      kind: agent
      note: no ticket checks
    - at: 2026-12-14T17:10:13.039973+00:00
      by: impl-92
      commands:
      - python3 -m unittest discover -s tests
      commit: 27bbe9d
      exit_code: 0
      files:
      - skills/standards-review/SKILL.md
      - tests/test_standards_review.py
      kind: agent
      note: no ticket checks
  orbit:
    review:
      reviewed_at: 2026-12-14T17:11:39.194758+00:00
      reviewed_by: orchestrator
      reviewed_kind: agent
      rounds: 2
      submitted_at: 2026-12-14T17:10:13.039973+00:00
      submitted_by: impl-92
      submitted_kind: agent
      verdict: approve
created_at: 2026-12-14T16:47:03.901267Z
updated_at: 2026-12-14T17:11:39.194758Z
resolved_at: 2026-12-14T17:11:39.194758Z
---

parent: US-14
delivers: [US-13, US-15]
kind: agent
repo: bedrock

## What to build
`/bedrock:standards-review` checks against the effective set of *rules*: the shipped *presets*, extended by the *library* and then by the project's own *standards files*, with the *rules* that are off dropped. It checks *presets* only, never *guidelines*, and checks an entry only on files of its languages; an `any` entry covers the whole context. It runs on a machine with no *machine config*, and skips with a note an entry the project names that is not on the machine, so it still completes in CI and in a cloud session.

## Acceptance criteria
- [ ] With no *machine config*, a review runs with the shipped *presets* and no error
- [ ] A *library* override of a shipped *rule* is the one applied; an off *rule* produces no *finding*
- [ ] A named entry missing on the machine gives a note and a completed review
- [ ] A design entry for one language is not checked on files of another
- [ ] *Guidelines* produce no *findings*
