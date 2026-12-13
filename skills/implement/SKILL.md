---
name: implement
description: "Implement one ticket, or a piece of work from the conversation, in an isolated worktree or branch: test-first, verified, committed, then reviewed. Or implement a whole spec across its tickets and repos. Use when the user gives a ticket or spec reference or describes work to build."
disable-model-invocation: true
---

# Implement

Build one piece of work, test-first, in its own worktree or branch.

Adapted from mattpocock/skills (`implement`), MIT License.

Two modes: ticket mode (sections 1-5, build steps in the `implementer` skill) builds one ticket; spec mode (section 6) orchestrates a whole spec across its tickets and repos. When `docs/agents/work-tracking.md` exists, both modes also follow section 7; when it is absent, ignore section 7 entirely.

## Read first

- `docs/agents/layout.md`: topology, repos, `isolation`, `verify`. If missing, tell the user to run `/bedrock:setup` and stop.
- `docs/agents/domain.md`: the glossaries and ADRs of the area; use their vocabulary.
- `docs/agents/issue-tracker.md`: follow its operations by name (fetch, ticket reference, and so on).

## 1. Find the work

- A ticket reference: fetch it, and its spec when it has one, through the tracker's "fetch". State the ticket's title before doing anything else.
- No reference: the work is what the user described in the conversation; state it in one line.
- Ask when the reference is ambiguous, or when it could be a spec rather than a ticket (ticket mode does not build a spec; use spec mode).
- A ticket with `kind: human` is refused: say it needs a person (credentials, an infra apply, manual config, a decision), list its manual steps, and stop. Never give it to an agent.
- An implementer dispatched from spec mode never asks the user: it reports `blocked: <id>` (via work tracking "ask" when section 7 applies).

## 2. Isolation setting

Read `isolation` in `layout.md`. When it is missing, ask once (this is not a setup rerun, only this question):

1. worktree + don't ask again (recommended)
2. worktree, just this time
3. new branch + don't ask again
4. new branch, just this time

"Don't ask again" adds only the `isolation:` line to `layout.md`, as the first line of the front matter, edited in the repo's main checkout, not inside the ticket worktree. Show that diff first and warn that the file is shared: it applies to everyone in this repo. Touch nothing else in `layout.md`. The "just this time" answers write nothing. Use the current branch, with no new branch or worktree, only when the user asks for it in words.

## 3. Verify command

When the context's `verify` is missing, detect one as `/bedrock:setup` question E / `layout.md` describes, show what was found and why, and confirm it with the user once. Then suggest re-running `/bedrock:setup` to record it. Never write `verify` into `layout.md` here.

## 4. Build

Call the Skill tool with "implementer" (ticket reference, repo path, base ref, and the isolation and verify just settled). It isolates, builds test-first, commits and does the work tracking; it is the one source for those steps (ADR 0004). Do not restate them here, and never paste them as text for a subagent.

## 5. Review

1. Call the Skill tool with "code-review" on the work.
2. Commit the fixes on top as a separate commit, staging only the paths the ticket owns, by name.
3. Report the branch, the base, the commits, the verify result, and any acceptance criterion not met. Do not merge, and do not push unless asked.

## 6. Spec mode

A spec reference (not a ticket) is the input. The goal: every ticket done, merged on its repo's integration branch, and one draft PR per repo. Pass context pointers only (ticket reference, branch, base); never repeat ticket text to a subagent.

1. **Read the graph.** Fetch the spec and expand it to its tickets as `/bedrock:ship` step 1 does. For each ticket keep `repo`, `kind`, status and `blocked_by` with edge types. Skip tickets already done. No ticket: stop.
2. **Integration branches.** Before any implementer starts, in every repo that has tickets, create `integration/<spec>` from that repo's base branch (`git -C <repo> branch integration/<spec> <base>`); reuse it when it exists. Stop on a dirty tree under `branch` isolation.
3. **Frontier.** A ticket is on the frontier when it is `kind: agent`, not done, and each blocker is satisfied:
   - `merge`: the upstream ticket is merged into its repo's integration branch.
   - `snapshot` / `release`: the upstream is merged, and the user has confirmed the artifact and the version to pin. Ask once per edge, name the artifact, and pin that version in the downstream ticket's brief.
   - `kind: human` tickets are never dispatched. A human ticket stays open until the user says it is done; its dependents stay blocked. List them as "waiting on you" (reference, title, manual steps) at every status report and in the final summary. Only after the user says it is done, mark it done through the adapter's "move status" (or close operation) so dependents unblock.
   - `after`, `related` and `ships_with` never block.
   - Order: with the optional operation "frontier order", dispatch the frontier in the order that operation returns; a frontier ticket it omits goes last.
4. **Dispatch.** One implementer subagent per frontier ticket, in the background, told only the ticket reference, its repo path and the integration branch to base on. It runs the `bedrock:implementer` skill (model-invocable; never this skill, which is user-only), which merges the integration branch tip into its branch before reporting; it does not review and does not merge. If it is refused or reports `blocked`, do not paste the steps or work around it: report the ticket as blocked and go on with the rest of the frontier (ADR 0004). Before the implementer creates `ticket/<id>`, check out `integration/<spec>` in that repo (`git -C <repo> switch integration/<spec>`) so the branch starts there. Use `isolation` from `layout.md`:
   - `worktree`: all frontier tickets of a repo run in parallel.
   - `branch`: one ticket at a time per repo, refusing a dirty tree; verify in step 5 runs on the integration branch only when no ticket branch is checked out in that repo.
   - Repos run in parallel either way.
5. **Merge and close.** When an implementer reports, a merger subagent merges its `ticket/<id>` into `integration/<spec>` in that repo and the verify command runs there. Right after the merge, mark the ticket done through the adapter's "move status" so dependents unblock; under work tracking, then "finish" its claim. A ticket that fails or leaves an acceptance criterion unmet is not merged: report it and keep its dependents blocked.
6. **Repeat.** Recompute the frontier after each merge and dispatch the new tickets. At each status report show done, running, blocked and waiting-on-you. With the optional operation "spec rollup", take the done, open, blocked and per-status counts from it instead of counting by hand; running and waiting-on-you still come from the run. Stop when nothing is runnable: either all agent tickets are done, or only human or unconfirmed `snapshot`/`release` edges remain; then ask the user. Under work tracking, do not finish or go to step 7 while an ask is open (section 7).
7. **Review and PRs.** When all tickets are done, once per repo run `code-review` (Skill tool, from here: a subagent cannot nest its reviewers) against its integration branch, fix findings in one implementer subagent, then open one draft PR per repo with the `pr` skill, and link them as `/bedrock:ship` does: each PR lists the others under "Related PRs". Drafts only; never merge or mark ready. Pushing needs the user's go-ahead.
8. **Clean up.** In the repo that owns each, remove its worktree (`git -C <repo> worktree remove .worktrees/<id>`) and delete the `ticket/<id>` branch once merged. Keep the integration branches (the PRs use them).
9. **Summary.** Per repo: integration branch, PR URL, tickets merged. Then tickets waiting on the user, tickets not done and why, and any unmet acceptance criteria.

## 7. Work tracking

Only when `docs/agents/work-tracking.md` exists; otherwise nothing here applies. Use its operations by name, with one agent identity `<name>` for the whole run (in spec mode, the dispatcher gives each implementer its own).

- **Implementer side.** Claim, heartbeat, checkpoint, blocked, submit and failure handling are written in the `implementer` skill (ADR 0004); this section covers only the dispatcher side. Give each implementer its own `<name>`.
- **Spec mode.** A `blocked: <id>` ticket does not stop the rest of the frontier. Surface every open ask at each status report, and do not finish or open PRs while one is open. Once the user answers (the "answer" operation), dispatch the next implementer on that ticket: "takeover" (`--steal`) only when the lease is held by someone else or is stale, otherwise a plain "claim"; then "checkpoint" with the blocker cleared. A stale claim found at step 1 is a "takeover", never a fresh claim.
- **Review loop (spec mode).** Only when the project's work-tracking copy has the optional operations "claim without overlap", "submit" and "review verdict" and the Board allows them (their gating); otherwise skip this bullet and keep step 5 as written.
  - Dispatch: claim each ticket with "claim without overlap", giving the implementer its own `<name>`. If the ticket returned is not on the frontier from step 3, "release" it. When nothing is claimable, wait for a running ticket to finish.
  - Implementer: submits before reporting, as the `implementer` skill says.
  - Merger: on a failed review (verify fails, a ticket check fails, or an acceptance criterion is unmet), record request-changes with the findings and re-dispatch an implementer per "review verdict". After the merge into `integration/<spec>` and a passing verify there, record approval instead of step 5's "move status" and "finish". A `needs_human` result is reported at each status report and in the summary, and not re-dispatched.
