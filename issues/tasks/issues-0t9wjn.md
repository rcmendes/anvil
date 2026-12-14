---
title: Rename setup to setup-project
status: done
key: ISSUES-84
resolution: completed
type: task
priority: medium
labels:
- kind:agent
parent: issues-9y0zt4
repository: anvil
reporter: rodrigomendes
source_key: bedrock:machine-config:rename-setup-project
properties:
  evidence:
    items:
    - at: 2026-12-14T16:55:44.245945+00:00
      by: impl-84
      commands:
      - python3 -m unittest discover -s tests
      commit: 2afcff9
      exit_code: 0
      files:
      - CODING_STANDARDS.md
      - CONTRIBUTING.md
      - README.md
      - evals/fixture.py
      - skills/ask/SKILL.md
      - skills/boot/SKILL.md
      - skills/decompose/SKILL.md
      - skills/grill/SKILL.md
      - skills/implement/SKILL.md
      - skills/retro/SKILL.md
      - skills/setup-project/SKILL.md
      - skills/setup-project/trackers/README.md
      - skills/setup-project/trackers/github.md
      - skills/setup-project/trackers/gitlab.md
      - skills/setup-project/trackers/jira.md
      - skills/setup-project/trackers/linear.md
      - skills/setup-project/trackers/local.md
      - skills/setup-project/trackers/orbit.md
      - skills/setup-project/trackers/orbit.policy-rules.md
      - skills/setup-project/trackers/orbit.work-tracking.md
      - skills/setup-project/trackers/other.md
      - skills/ship/SKILL.md
      - skills/specify/SKILL.md
      - skills/standards-review/SKILL.md
      - skills/standards-review/format.md
      - skills/walkthrough/SKILL.md
      - tests/test_flow_contracts.py
      kind: agent
      note: no ticket checks
    - at: 2026-12-14T16:57:10.329234+00:00
      by: impl-84
      commands:
      - python3 -m unittest discover -s tests:0
      commit: cfc52ad
      files:
      - README.md
      - tests/test_flow_contracts.py
      kind: agent
  orbit:
    review:
      reviewed_at: 2026-12-14T16:58:02.636259+00:00
      reviewed_by: orchestrator
      reviewed_kind: agent
      rounds: 2
      submitted_at: 2026-12-14T16:57:10.329234+00:00
      submitted_by: impl-84
      submitted_kind: agent
      verdict: approve
created_at: 2026-12-14T16:47:00.789424Z
updated_at: 2026-12-14T16:58:02.636259Z
resolved_at: 2026-12-14T16:58:02.636259Z
---

parent: US-24
kind: agent
repo: bedrock

## What to build
Everywhere a live file names the `setup` skill, the skill is called `setup-project`: the skill folder, the README, the messages that tell the developer to run it, the tests and the evals. There is no alias. Reports of past runs and ADRs 0001 to 0004 keep the old name, because they record what was run under it. This goes first because it edits the files the next tickets also edit.

## Acceptance criteria
- [ ] No live file still contains `/bedrock:setup`, and the old name remains only in past reports and ADRs 0001 to 0004
- [ ] The skill folder and its frontmatter name are `setup-project`, and the tracker adapters still resolve from it
- [ ] The evals' fixture and the contract tests read the new location
- [ ] The full test suite passes
