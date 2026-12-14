---
title: Move the shipped presets into the config catalog
status: done
key: ISSUES-85
resolution: completed
type: task
priority: medium
labels:
- edge:merge
- kind:agent
links:
- type: blocks
  target: issues-0t9wjn
parent: issues-9y0zt4
checkpoint:
  by: impl-85
  at: 2026-12-14T17:00:20.040704Z
  progress: review fixes @5893d0f
  next: await review
repository: anvil
reporter: rodrigomendes
source_key: bedrock:machine-config:move-catalog-to-config
properties:
  evidence:
    items:
    - at: 2026-12-14T16:58:57.271942+00:00
      by: impl-85
      commands:
      - python3 -m unittest discover -s tests
      commit: 873d8c1
      exit_code: 0
      files:
      - skills/boot/SKILL.md
      - skills/config/library/design/ddd.md
      - skills/config/library/design/hexagonal.md
      - skills/config/library/format.md
      - skills/config/library/languages/go.md
      - skills/config/library/languages/kotlin.md
      - skills/config/library/languages/rust.md
      - skills/config/library/languages/typescript.md
      - skills/setup-project/SKILL.md
      - skills/standards-review/SKILL.md
      - tests/test_config_catalog.py
      kind: agent
      note: no ticket checks
    - at: 2026-12-14T17:00:20.189450+00:00
      by: impl-85
      commands:
      - python3 -m unittest discover -s tests
      commit: 5893d0f
      exit_code: 0
      files:
      - skills/boot/SKILL.md
      - skills/config/library/design/ddd.md
      - skills/config/library/design/hexagonal.md
      - skills/config/library/format.md
      - skills/config/library/languages/go.md
      - skills/config/library/languages/kotlin.md
      - skills/config/library/languages/rust.md
      - skills/config/library/languages/typescript.md
      - skills/setup-project/SKILL.md
      - skills/standards-review/SKILL.md
      - tests/test_config_catalog.py
      kind: agent
      note: no ticket checks
  orbit:
    review:
      reviewed_at: 2026-12-14T17:00:59.496708+00:00
      reviewed_by: orchestrator
      reviewed_kind: agent
      rounds: 2
      submitted_at: 2026-12-14T17:00:20.189450+00:00
      submitted_by: impl-85
      submitted_kind: agent
      verdict: approve
created_at: 2026-12-14T16:47:00.934997Z
updated_at: 2026-12-14T17:00:59.496708Z
resolved_at: 2026-12-14T17:00:59.496708Z
---

parent: US-23
kind: agent
repo: bedrock

## What to build
The shipped *presets* (`kotlin`, `typescript`, `go`, `rust`, `ddd`, `hexagonal`) and the *rule* format definition live in the `config` skill, which `standards-review`, `setup-project` and `boot` read them from by a relative cross-skill reference. Every shipped file carries front matter: `name`, `description`, a required `applies-to` (`any` for `ddd` and `hexagonal`, the language for the others), `kind` for *design profiles*, and `extensions` for languages. The format definition states that a shipped *rule* id is never reused. A developer who never runs `config` reviews exactly as before.

## Acceptance criteria
- [ ] `standards-review` loads the same shipped *rules* from the new place, and its output on the existing planted cases is unchanged
- [ ] Every shipped file has front matter with a valid `applies-to`
- [ ] The format definition says a shipped id is never reused, and names retired ids as retired
- [ ] Skill-structure tests find every file the three skills name
- [ ] The full test suite passes
