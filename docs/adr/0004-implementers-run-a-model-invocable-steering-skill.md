# Implementers run a model-invocable `implementer` skill; the dispatcher reviews

`/bedrock:implement` is user-only (`disable-model-invocation`), so a subagent that spec mode dispatched could not run it: the Skill tool refused, and orchestrators improvised by pasting the steps as text, which ran under different rules per ticket and ended in a self-review (ATLAS-90).

Decisions:

1. Implementers never invoke `bedrock:implement`. The user-only flag stays: the entry point is still the user's.
2. The build steps live in one model-invocable skill, `bedrock:implementer` (isolate, verify, build with `tdd`, commit, work-tracking calls, `blocked`). It is the brief for every dispatched subagent; the dispatcher passes the ticket reference, repo path, base and agent name. Isolation and verify come from the brief first, then `layout.md`, so a "just this time" answer in ticket mode still works.
3. If a dispatched subagent is refused or reports `blocked`, the orchestrator does not paste the steps or otherwise work around it. It surfaces the ticket to the user as blocked and continues the rest of the frontier.
4. The implementer never reviews. Before merging a ticket branch, the orchestrator runs `code-review` on it; findings go to a re-dispatched implementer on the same branch, and after 2 failed rounds the ticket is blocked. A final `code-review` per repo on the integration branch, before the PRs, catches what spans tickets. Where the Board has the review loop, the pre-merge review is the one recorded as the verdict (request-changes or approve) and the Board's `max_attempts` replaces the 2-round cap; a Board without that rule keeps the 2-round cap, since such a Board never escalates on its own.
5. Ticket mode of `implement` calls `implementer` for its build steps, so they are written once. The user-facing parts (finding the work, the isolation question, verify confirmation, review) stay in `implement`; when `implementer` reports `blocked` there, `implement` asks the user and resumes it with the answer.

6. Re-dispatch. A blocked ticket in spec mode without work tracking is not a dead end: the orchestrator asks the user at the next status report and re-dispatches with the answer in the brief. A re-dispatched implementer (after review findings, an answer, or a merge conflict with an integration branch that moved) keeps the same agent name, so it holds its own lease; the orchestrator finishes the claim only after the merge. Merge conflicts are resolved by a re-dispatched implementer, which merges the new tip and re-verifies; it is re-reviewed only if the conflict touched its code.

Why the dispatcher reviews: subagents can nest sub-agents (up to three layers by default, `CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH`), so the implementer could run `code-review` itself. It does not, because an author reviewing its own work is the self-review ATLAS-90 produced, and because the review would break where the depth is set to 1.

Consequences: the orchestrator's context grows with one review per ticket plus one per repo; reviews run serially there while builds run in parallel. There is no cap on concurrent implementers; add one when a run shows the cost.

Considered and rejected: dropping the user-only flag on `implement` (a model could then start whole specs unprompted); a separate model-invocable copy of `implement` (two copies drift); letting orchestrators paste the steps (the status quo this fixes); review inside the implementer (self-review); review on the integration branch only (a bad ticket merges and its dependents build on it).
