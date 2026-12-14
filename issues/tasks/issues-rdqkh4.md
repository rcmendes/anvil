---
title: 'Make bedrock:grill code-aware: check code on demand and orient on existing code'
status: done
key: ISSUES-36
resolution: completed
type: task
priority: low
repository: anvil
reporter: rodrigomendes
created_at: 2026-12-11T02:35:24.565519Z
updated_at: 2026-12-11T02:50:48.576318Z
resolved_at: 2026-12-11T02:50:48.576318Z
---

Today bedrock:grill loads layout.md/GLOSSARY-MAP.md then hands off to Pocock grilling, which only looks up facts on demand.

Proposed, in skills/grill/SKILL.md between boot and the interview:
- When a question touches existing behaviour, a sub-agent checks the code first and the recommended answer cites what it found.
- Optional orientation step, only when the plan touches existing code: a sub-agent reads the repos named in layout.md and returns a short summary of boundaries, key terms and glossary contradictions. Skip for greenfield grills.

## Acceptance criteria
- [ ] grill SKILL.md documents the on-demand code check
- [ ] grill SKILL.md documents the optional orientation step and when to skip it
- [ ] Raw file contents never enter the main context, only the summary