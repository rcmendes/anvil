# Implementer subagents run a model-invocable `implementer` skill; review stays with the orchestrator

`/bedrock:implement` is user-only (`disable-model-invocation`), so a subagent that spec mode dispatches could not run it: the Skill tool refused, and orchestrators improvised by pasting the steps as text, which ran under different rules per ticket (ATLAS-90).

Decisions:

1. Implementers never invoke `bedrock:implement`. The user-only flag stays: the entry point is still the user's.
2. The build steps live in one model-invocable skill, `bedrock:implementer` (isolate, verify, build with `tdd`, commit, work-tracking calls, `blocked`). It is the brief for every dispatched subagent; the dispatcher passes only ticket reference, repo path, base and agent name.
3. If a dispatched subagent reports a refusal or `blocked`, the orchestrator does not paste the steps or otherwise work around it. It surfaces the ticket to the user as blocked and continues the rest of the frontier.
4. `code-review` spawns sub-agents and a subagent cannot nest them, so the implementer does no review. Review runs in the orchestrator, once per repo on the integration branch (spec mode step 7); in ticket mode `implement` reviews after the implementer returns.
5. Ticket mode of `implement` calls `implementer` for its build steps, so they are written once. The user-facing parts (finding the work, the isolation question, the review) stay in `implement`.

Consequences: a ticket is no longer reviewed before its merge in spec mode; a defect surfaces at the integration-branch review. The per-ticket review loop (submit, review verdict) is unchanged where the Board allows it.

Considered and rejected: dropping the user-only flag on `implement` (a model could then start whole specs unprompted); a separate model-invocable copy of `implement` (two copies drift); letting orchestrators paste the steps (the status quo this fixes).
