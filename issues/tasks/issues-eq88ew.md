---
title: Ship Codex and Devin plugin manifests
status: done
key: ISSUES-96
resolution: completed
type: task
priority: medium
labels:
- kind:agent
parent: issues-mpvc15
verification: Install the checkout into Codex (local marketplace) and Devin (local plugin), list the skills, then remove both
repository: anvil
reporter: rodrigomendes
source_key: anvil:multi-harness:01-plugin-manifests
properties:
  touches:
    paths:
    - skills
    - .codex-plugin
    - .devin-plugin
    - .agents/plugins
    - tests/test_skills.py
created_at: 2026-12-14T21:46:32.788779Z
updated_at: 2026-12-14T21:52:01.819102Z
resolved_at: 2026-12-14T21:52:01.819102Z
---

## What to build
A **Codex user** adds the Anvil repo as a Codex plugin marketplace and installs Anvil. A **Devin user** installs it with Devin's plugin installer and sees every skill under the `anvil:` names. A Codex manifest, a Devin manifest and a Codex marketplace file sit next to the existing Claude manifest, with the same name, version and description. The *verify command* fails when the three differ.

Parent story: US-01. Also delivers: US-02, US-20.

## Acceptance criteria
- [ ] Codex lists Anvil in a marketplace added from a local checkout, and installs it; its installed copy holds every skill folder and its sibling folders
- [ ] `devin plugins install` from a local checkout lists every skill under `/anvil:`
- [ ] A structural test fails when the name, version or description differ across the three manifests
- [ ] Claude Code's manifest and install are unchanged
