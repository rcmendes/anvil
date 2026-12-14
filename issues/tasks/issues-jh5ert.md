---
title: Offer the catalog and machine defaults in setup-project
status: done
key: ISSUES-91
resolution: completed
type: task
priority: medium
labels:
- edge:merge
- kind:agent
links:
- type: blocks
  target: issues-vzwh4e
- type: blocks
  target: issues-aadz4f
parent: issues-9y0zt4
checkpoint:
  by: impl-91
  at: 2026-12-14T17:19:04.235245Z
  progress: review findings fixed @c93faac
  next: review
repository: anvil
reporter: rodrigomendes
source_key: bedrock:machine-config:setup-project-catalog
properties:
  evidence:
    items:
    - at: 2026-12-14T17:17:01.894367+00:00
      by: impl-91
      commands:
      - python3 -m unittest discover -s tests
      commit: c909b56
      exit_code: 0
      files:
      - skills/setup-project/SKILL.md
      - skills/setup-project/scripts/catalog.py
      - skills/config/library/format.md
      - tests/test_setup_project_catalog.py
      kind: agent
      note: no ticket checks
    - at: 2026-12-14T17:19:06.686938+00:00
      by: impl-91
      commands:
      - python3 -m unittest discover -s tests
      commit: c93faac
      exit_code: 0
      files:
      - skills/setup-project/SKILL.md
      - skills/setup-project/scripts/catalog.py
      - skills/implement/SKILL.md
      - skills/standards-review/SKILL.md
      - tests/test_setup_project_catalog.py
      - tests/test_flow_contracts.py
      kind: agent
      note: review findings fixed
  orbit:
    review:
      reviewed_at: 2026-12-14T17:20:16.620925+00:00
      reviewed_by: orchestrator
      reviewed_kind: agent
      rounds: 2
      submitted_at: 2026-12-14T17:19:06.686938+00:00
      submitted_by: impl-91
      submitted_kind: agent
      verdict: approve
created_at: 2026-12-14T16:47:03.337597Z
updated_at: 2026-12-14T17:20:16.620925Z
resolved_at: 2026-12-14T17:20:16.620925Z
---

parent: US-09
delivers: [US-10, US-11, US-12]
kind: agent
repo: bedrock

## What to build
`/bedrock:setup-project` lists the shipped *presets* and the *library* entries that match the languages it detected, and offers *guidelines* opt-in like *design profiles*. It recommends the developer's *machine defaults* and lets the project choose otherwise; a preference with no project counterpart is never asked. It writes only names to `layout.md`, with a new optional `guidelines` key beside `standards` and `design`. When there is no *library*, it says once that `/bedrock:config` adds the developer's own entries. A re-run re-offers the standards questions with current choices preselected and new entries listed, and shows a diff before touching anything.

## Acceptance criteria
- [ ] An entry is offered only when its `applies-to` is `any` or names a detected language
- [ ] The *machine defaults* appear as the recommended answers and can be overridden
- [ ] `layout.md` gets names only, and no *library* file is copied into the project
- [ ] On a machine with no *library*, the hint appears once
- [ ] A re-run on a project that already has the keys preselects them and changes nothing else without a diff
