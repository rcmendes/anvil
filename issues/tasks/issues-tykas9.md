---
title: 'Decide how spec-mode implementer subagents run ticket mode: skill, inline steps, or a steering skill'
status: done
key: ISSUES-82
resolution: completed
type: task
priority: medium
repository: anvil
reporter: rodrigomendes
created_at: 2026-12-12T23:56:10.238174Z
updated_at: 2026-12-14T01:06:23.083315Z
resolved_at: 2026-12-14T01:06:23.083315Z
---

Problem
-------
`/bedrock:implement` spec mode (section 6, step 4) dispatches one implementer subagent per frontier ticket and says it "runs this skill's ticket mode (sections 1-5, including `tdd`)". In practice a subagent cannot do that: the Skill tool refuses `bedrock:implement` for it because the skill is user-only (`disable-model-invocation`), and the refusal adds "do not replicate this workflow by other means".

Seen on ATLAS-90 (atlas repo, 2026-12-12), a spec with three tickets:
- Both dispatched subagents stopped at that refusal. One recorded a blocker and ran `orbit ask`, so its ticket went `needs_human`.
- The orchestrator then handed one subagent the ticket-mode steps as plain text. That worked: three commits, tests green, but its `code-review` was a self-review (the two review sub-agents were not spawned).
- The same move for the second ticket was denied by auto mode as working around the restriction. Result: two tickets built under different rules, and the run stopped on a human decision.

So spec mode as written cannot run unattended, and the workaround is both unsanctioned and uneven.

Questions to settle
-------------------
1. Should implementers ever invoke `bedrock:implement`? If yes, the user-only flag has to go, or spec mode needs a separate model-invocable entry point.
2. If implementers get the steps as text, where does that text live so it is not improvised each run? A steering skill (for example `bedrock:implementer`, model-invocable, ticket mode steps 1-5 only, plus the work-tracking calls: heartbeat, checkpoint, ask) would be the shared brief for every dispatched subagent.
3. Should the orchestrator be told in the skill what to do when a subagent hits a refusal, instead of improvising? Options: surface to the user, or fall back to the steering skill.
4. Review: `code-review` spawns its own sub-agents. A subagent cannot nest them, so the per-ticket review may need to move to the orchestrator, after the merge, or onto the integration branch only.
5. Does one source of truth for ticket mode (the steering skill, with `implement` ticket mode calling it too) remove the duplication between sections 1-5 and 6?

Acceptance
----------
- A decision recorded (ADR or note in the spec-mode section) on questions 1-5.
- Spec mode runs end to end on a multi-ticket spec without a human having to start a skill by hand, or says plainly in the skill text that it cannot and what the user must run.
- Subagent brief is one reusable artefact, not rewritten per dispatch.
