---
title: Write the guide and validate its examples
status: done
key: ISSUES-94
resolution: completed
type: task
priority: medium
labels:
- edge:merge
- kind:agent
links:
- type: blocks
  target: issues-aybmbf
- type: blocks
  target: issues-aadz4f
- type: blocks
  target: issues-jh5ert
- type: blocks
  target: issues-pat4jf
- type: blocks
  target: issues-cb185a
parent: issues-9y0zt4
checkpoint:
  by: impl-94
  at: 2026-12-14T19:59:26.096309Z
  progress: guide, examples, test, README done @99c8cb7
  next: submit
repository: anvil
reporter: rodrigomendes
source_key: bedrock:machine-config:config-guide
properties:
  evidence:
    items:
    - at: 2026-12-14T19:59:30.287945+00:00
      by: impl-94
      commands:
      - python3 -m unittest discover -s tests
      commit: 99c8cb7
      exit_code: 0
      files:
      - docs/config.md
      - docs/examples/library
      - tests/test_config_guide.py
      - README.md
      - skills/standards-review/SKILL.md
      kind: agent
      note: 224 tests OK
    - at: 2026-12-14T20:01:52.245753+00:00
      by: impl-94
      commands:
      - python3 -m unittest discover -s tests
      commit: 7a86dc3
      exit_code: 0
      files:
      - docs/config.md
      - skills/config/library/format.md
      - tests/test_config_guide.py
      kind: agent
      note: review fixes; 224 tests OK
  orbit:
    review:
      reviewed_at: 2026-12-14T20:03:07.794079+00:00
      reviewed_by: orchestrator
      reviewed_kind: agent
      rounds: 2
      submitted_at: 2026-12-14T20:01:52.245753+00:00
      submitted_by: impl-94
      submitted_kind: agent
      verdict: approve
created_at: 2026-12-14T16:47:04.756141Z
updated_at: 2026-12-14T20:03:07.794079Z
resolved_at: 2026-12-14T20:03:07.794079Z
---

parent: US-25
delivers: [US-26]
kind: agent
repo: bedrock

## What to build
A guide explains in detail how to configure the *library* and the *machine defaults* and how to extend the shipped *presets*: *machine config* versus project config; first steps and the tree; every `config.yaml` key and the question it feeds; the front matter and body of each entry type; a recipe for a new language, for replacing, switching off and adding a *rule* of a shipped *preset*, for a *design profile* of each kind, for a *guideline*, and for drafting from a source; how a project uses entries; who consumes them and what is not checked; sharing and portability; and health checks with `doctor`. The README gets a short section linking to it. The examples are real files forming a working *library*, and a test validates them with the helper.

## Acceptance criteria
- [ ] The guide has the nine sections in that order and a recipe for each entry kind
- [ ] The README links to the guide, and the generated *library* README points to it
- [ ] The example *library* passes the validation, and a test fails when it does not
- [ ] The guide's commands use `/bedrock:setup-project` and `/bedrock:config`
- [ ] The full test suite passes
