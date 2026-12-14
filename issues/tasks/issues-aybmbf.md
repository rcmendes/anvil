---
title: Draft library entries from a source
status: done
key: ISSUES-89
resolution: completed
type: task
priority: medium
labels:
- edge:merge
- kind:agent
links:
- type: blocks
  target: issues-vzwh4e
parent: issues-9y0zt4
checkpoint:
  by: impl-89
  at: 2026-12-14T17:14:22.320703Z
  progress: built @11deed6
  next: review
repository: anvil
reporter: rodrigomendes
source_key: bedrock:machine-config:config-drafting
properties:
  evidence:
    items:
    - at: 2026-12-14T17:14:22.466748+00:00
      by: impl-89
      commands:
      - python3 -m unittest discover -s tests
      commit: 11deed6
      exit_code: 0
      files:
      - skills/config/SKILL.md
      - skills/config/scripts/entry.py
      - tests/test_config_entry.py
      kind: agent
      note: no ticket checks
    - at: 2026-12-14T17:16:22.348020+00:00
      by: impl-89
      commands:
      - python3 -m unittest discover -s tests
      exit_code: 0
      kind: agent
  orbit:
    review:
      reviewed_at: 2026-12-14T17:17:36.155768+00:00
      reviewed_by: orchestrator
      reviewed_kind: agent
      rounds: 2
      submitted_at: 2026-12-14T17:16:22.348020+00:00
      submitted_by: impl-89
      submitted_kind: agent
      verdict: approve
created_at: 2026-12-14T16:47:02.579746Z
updated_at: 2026-12-14T17:17:36.155768Z
resolved_at: 2026-12-14T17:17:36.155768Z
---

parent: US-02
delivers: [US-03, US-04, US-07]
kind: agent
repo: bedrock

## What to build
`/bedrock:config` drafts an entry from a source the developer names (their `CLAUDE.md`, a document or a URL): a language *preset*, a *design profile* (a style or a pattern, for any language or a list), or a *guideline* in fixed sections. It shows the draft and writes only after a yes. A draft from a URL keeps the URL as the source of its *rules*. A language with no shipped *preset* gets its `extensions`. After codifying part of the `CLAUDE.md`, it points out the duplicated text and offers to remove it, showing the diff and editing only after a yes.

## Acceptance criteria
- [ ] No entry is written, and the `CLAUDE.md` is not edited, before the draft or diff is shown and confirmed
- [ ] An entry drafted from a URL carries the URL as its source
- [ ] A new language gets `extensions` in its front matter
- [ ] A *guideline* has the fixed sections and no ids or severities
- [ ] The written entry passes the validation
