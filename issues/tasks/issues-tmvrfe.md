---
title: Add the capability map and link it from every skill
status: done
key: ISSUES-97
resolution: completed
type: task
priority: medium
labels:
- kind:agent
parent: issues-mpvc15
repository: anvil
reporter: rodrigomendes
source_key: anvil:multi-harness:02-capability-map
properties:
  touches:
    paths:
    - skills
created_at: 2026-12-14T21:46:32.816214Z
updated_at: 2026-12-14T21:53:45.310010Z
resolved_at: 2026-12-14T21:53:45.310010Z
---

## What to build
An **Anvil user** in any *harness* gets the same skills with documented fallbacks. A new capability map beside the skill folders gives, for each Claude feature, the Codex and Devin equivalent or the fallback. Without a Skill tool, the skill follows the named skill's instructions in place: a namespaced name wins, and an ambiguous bare name stops the skill. Without a usable multiple-choice tool, it asks in numbered text blocks. Without parallel sub-agents, *spec mode* dispatches *Implementers* one at a time. A refused action stops the skill as a blocker; reading a script to infer its output counts as a workaround. The fallbacks apply to Pocock's skills too. The map lists the degraded skills per *harness*. Every skill links the map once; implement and the *Implementer* also state the refusal rule. Claude wording stays unchanged.

Parent story: US-08. Also delivers: US-09, US-10, US-11, US-12, US-13.

## Acceptance criteria
- [ ] The capability map has an entry for skill calls, multiple-choice questions, parallel sub-agents and refused actions, says they apply to Pocock's skills, and lists degraded skills per harness
- [ ] The skill-call fallback resolves a namespaced name and stops on an ambiguous bare name
- [ ] The refusal rule says in plain words that inferring a script's output is a workaround; implement and the Implementer carry it
- [ ] Every SKILL.md links the capability map exactly once; a structural test fails when one does not
- [ ] No existing Claude wording in any skill is removed or reworded
