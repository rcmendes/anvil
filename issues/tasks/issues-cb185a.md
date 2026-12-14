---
title: Pass the effective rule set to code-review and implementers
status: done
key: ISSUES-93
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
  by: impl-93
  at: 2026-12-14T17:06:48.935984Z
  progress: review findings fixed @30e427a
  next: await review
repository: anvil
reporter: rodrigomendes
source_key: bedrock:machine-config:implement-rule-set
properties:
  evidence:
    items:
    - at: 2026-12-14T17:05:16.788965+00:00
      by: impl-93
      commands:
      - python3 -m unittest discover -s tests
      commit: 8531c2e
      exit_code: 0
      files:
      - skills/implement/SKILL.md
      - skills/implementer/SKILL.md
      - tests/test_flow_contracts.py
      kind: agent
      note: no ticket checks
    - at: 2026-12-14T17:06:52.691788+00:00
      by: impl-93
      commands:
      - python3 -m unittest discover -s tests
      commit: 30e427a
      exit_code: 0
      files:
      - skills/implement/SKILL.md
      - tests/test_flow_contracts.py
      kind: agent
      note: Review findings 1-5 fixed test-first
  orbit:
    review:
      reviewed_at: 2026-12-14T17:07:59.552792+00:00
      reviewed_by: orchestrator
      reviewed_kind: agent
      rounds: 2
      submitted_at: 2026-12-14T17:06:52.691788+00:00
      submitted_by: impl-93
      submitted_kind: agent
      verdict: approve
created_at: 2026-12-14T16:47:04.380155Z
updated_at: 2026-12-14T17:07:59.552792Z
resolved_at: 2026-12-14T17:07:59.552792Z
---

parent: US-17
delivers: [US-18, US-19]
kind: agent
repo: bedrock

## What to build
`/bedrock:implement` builds the effective *rule* set for the contexts it works in and gives its path to `code-review` and to the brief of every *implementer*, in both modes, so Pocock's review, which reads standards only from files in the repo, and the *implementer* both see the project's *rules*. In the pre-merge review only `hard` *findings* from *presets* and *findings* against the ticket send an *implementer* back and count toward the round cap. *Findings* of `judgement` severity are listed in the status report and in the pull request.

## Acceptance criteria
- [ ] The brief of each *implementer* and the `code-review` call both carry the same path
- [ ] A `judgement` *finding* from a *preset* does not re-dispatch and appears in the status report
- [ ] A `hard` *finding* re-dispatches and counts toward the 2-round cap
- [ ] The `implementer` skill tells the *implementer* to follow the set while it builds
- [ ] Contract tests pin the brief field and the re-dispatch policy
