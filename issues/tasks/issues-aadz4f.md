---
title: Add the doctor skill and let boot delegate to it
status: done
key: ISSUES-90
resolution: completed
type: task
priority: medium
labels:
- edge:merge
- kind:agent
links:
- type: blocks
  target: issues-7w9fx7
parent: issues-9y0zt4
checkpoint:
  by: impl-90
  at: 2026-12-14T17:14:26.404389Z
  progress: review findings fixed @6942b09
  next: re-review
repository: anvil
reporter: rodrigomendes
source_key: bedrock:machine-config:doctor-skill
properties:
  evidence:
    items:
    - at: 2026-12-14T17:12:43.713233+00:00
      by: impl-90
      commands:
      - python3 -m unittest discover -s tests
      commit: b1378ec
      exit_code: 0
      files:
      - skills/boot/SKILL.md
      - skills/doctor/SKILL.md
      - skills/doctor/scripts/doctor.py
      - tests/test_config_catalog.py
      - tests/test_doctor.py
      kind: agent
      note: no ticket checks
    - at: 2026-12-14T17:14:31.249722+00:00
      by: impl-90
      commands:
      - python3 -m unittest discover -s tests
      commit: 6942b09
      exit_code: 0
      files:
      - CODING_STANDARDS.md
      - CONTRIBUTING.md
      - skills/boot/SKILL.md
      - tests/test_flow_contracts.py
      kind: agent
      note: 'review fixes: doctor named in model-invocable lists, boot passes --root'
  orbit:
    review:
      reviewed_at: 2026-12-14T17:15:21.636850+00:00
      reviewed_by: orchestrator
      reviewed_kind: agent
      rounds: 2
      submitted_at: 2026-12-14T17:14:31.249722+00:00
      submitted_by: impl-90
      submitted_kind: agent
      verdict: approve
created_at: 2026-12-14T16:47:02.951449Z
updated_at: 2026-12-14T17:15:21.636850Z
resolved_at: 2026-12-14T17:15:21.636850Z
---

parent: US-20
delivers: [US-21, US-22]
kind: agent
repo: bedrock

## What to build
`/bedrock:doctor` diagnoses and changes nothing, in two scopes. The project scope covers the layout and its sibling files, the workspace and glossary maps, the tracker adapter copy, the Board's members, the `.gitignore` entries, and the *presets*, *design profiles* and *guidelines* the project names. The machine scope runs the helper's validation. `/bedrock:boot` takes its project checks from it and keeps none of its own, and the `setup-project` re-run reads its diagnoses from it. The skill can be invoked by the model, because `boot` calls it.

## Acceptance criteria
- [ ] `doctor` changes no file in either scope
- [ ] A planted fault of each kind it covers is reported with its file
- [ ] `boot` reports the same mismatches as before while holding no validation logic of its own
- [ ] A missing *machine config* is a note
- [ ] The skill has no `disable-model-invocation`, and a contract test pins it
