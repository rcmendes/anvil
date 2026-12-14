---
title: Create the config skill with the machine config tree
status: done
key: ISSUES-88
resolution: completed
type: task
priority: medium
labels:
- edge:merge
- kind:agent
links:
- type: blocks
  target: issues-5h7qjq
- type: blocks
  target: issues-7w9fx7
parent: issues-9y0zt4
checkpoint:
  by: impl-88
  at: 2026-12-14T17:10:09.196465Z
  progress: config skill, helper, tests, eval @95b703b
  next: none, submitted
repository: anvil
reporter: rodrigomendes
source_key: bedrock:machine-config:config-skill
properties:
  evidence:
    items:
    - at: 2026-12-14T17:10:09.341708+00:00
      by: impl-88
      commands:
      - python3 -m unittest discover -s tests
      commit: 95b703b
      exit_code: 0
      files:
      - evals/graders.py
      - evals/run.py
      - skills/config/SKILL.md
      - skills/config/scripts/machine.py
      - tests/test_eval_graders.py
      - tests/test_machine_config.py
      kind: agent
      note: 'live eval config: pass (BEDROCK_HOME temp folder)'
    - at: 2026-12-14T17:12:16.823805+00:00
      by: impl-88
      commands:
      - python3 -m unittest discover -s tests (exit 0, 152 tests)
      commit: 73d8843
      files:
      - skills/config/scripts/machine.py
      - evals/graders.py
      - evals/run.py
      - skills/config/SKILL.md
      - tests/test_machine_config.py
      - tests/test_eval_graders.py
      kind: agent
      note: review findings fixed; live eval not run
  orbit:
    review:
      reviewed_at: 2026-12-14T17:13:19.643081+00:00
      reviewed_by: orchestrator
      reviewed_kind: agent
      rounds: 2
      submitted_at: 2026-12-14T17:12:16.823805+00:00
      submitted_by: impl-88
      submitted_kind: agent
      verdict: approve
created_at: 2026-12-14T16:47:02.046118Z
updated_at: 2026-12-14T17:13:19.643081Z
resolved_at: 2026-12-14T17:13:19.643081Z
---

parent: US-01
delivers: [US-08, US-27]
kind: agent
repo: bedrock

## What to build
`/bedrock:config` creates the *machine config* folder with its fixed tree and a short README on the first run, and never overwrites or removes an existing entry on a later run. `BEDROCK_HOME` moves the folder. A `config.yaml` holds the *machine defaults*: the preferred *isolation*, and per language the *design profiles* and *guidelines* the developer usually picks. After it writes, it runs the validation from the helper and shows the result. The skill is user-only. Every eval and test that touches the *machine config* runs against a temporary folder.

## Acceptance criteria
- [ ] Run twice on an empty machine, the second run changes nothing; with `BEDROCK_HOME` set, nothing outside that folder is touched
- [ ] `config.yaml` records an *isolation* default and per-language choices, and rejects an unknown *isolation* value
- [ ] The validation result is shown after every write
- [ ] No test or eval reads or writes the real *machine config*
- [ ] A live eval of the first run passes against a temporary folder
