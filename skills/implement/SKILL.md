---
name: implement
description: "Implement one ticket, or a piece of work from the conversation, in an isolated worktree or branch: test-first, verified, committed, then reviewed. Or implement a whole spec across its tickets and repos. Use when the user gives a ticket or spec reference or describes work to build."
disable-model-invocation: true
triggers: [user]
---

# Implement

When a Claude feature this skill names is missing or unusable in your harness — no Skill tool, no multiple-choice tool, no parallel sub-agents, or a refused action — follow the fallback in [the capability map](../harnesses.md) (ADR 0007).

A refused action ends the step as a blocker: when the harness's sandbox or approval mode refuses a git write, a script run or a network call, stop and report the refusal — never find another way around it, here or in a dispatched subagent's work. Reading a script to infer what it would print, instead of running it, is a workaround and is forbidden; every result reported comes from a real run.

Build one piece of work, test-first, in its own worktree or branch.

Adapted from mattpocock/skills (`implement`), MIT License.

Two modes: ticket mode (sections 1-5, build steps in the `implementer` skill) builds one ticket; spec mode (section 6) orchestrates a whole spec across its tickets and repos. When `docs/agents/work-tracking.md` exists, both modes also follow section 7; when it is absent, ignore section 7 entirely.

## Read first

- `docs/agents/layout.md`: topology, repos, `isolation`, `verify`. If missing, tell the user to run `/anvil:setup-project` and stop.
- `docs/agents/domain.md`: the glossaries and ADRs of the area; use their vocabulary.
- `docs/agents/issue-tracker.md`: follow its operations by name (fetch, ticket reference, and so on).

## 1. Find the work

- A ticket reference: fetch it, and its spec when it has one, through the tracker's "fetch". State the ticket's title before doing anything else.
- No reference: the work is what the user described in the conversation; state it in one line.
- Ask when the reference is ambiguous, or when it could be a spec rather than a ticket (ticket mode does not build a spec; use spec mode).
- A ticket with `kind: human` is refused: say it needs a person (credentials, an infra apply, manual config, a decision), list its manual steps, and stop. Never give it to an agent.

## 2. Isolation setting

Read `isolation` in `layout.md`. When it is missing, ask once (this is not a setup rerun, only this question):

1. worktree + don't ask again (recommended)
2. worktree, just this time
3. new branch + don't ask again
4. new branch, just this time

"Don't ask again" adds only the `isolation:` line to `layout.md`, as the first line of the front matter, edited in the repo's main checkout, not inside the ticket worktree. Show that diff first and warn that the file is shared: it applies to everyone in this repo. Touch nothing else in `layout.md`. The "just this time" answers write nothing. Use the current branch, with no new branch or worktree, only when the user asks for it in words.

## 3. Verify command

When the context's `verify` is missing, detect one as `/anvil:setup-project` question E / `layout.md` describes, show what was found and why, and confirm it with the user once. Then suggest re-running `/anvil:setup-project` to record it. Never write `verify` into `layout.md` here.

## 4. Build

First build the effective rule set (ADR 0005), once per context the work touches. The resolver is `../config/scripts/resolve.py`, relative to this installed SKILL.md (`skills/config/scripts/resolve.py` of this plugin), not your cwd, which is the user's repo. Resolve its absolute path once as `<resolver>` and run `python3 -B <resolver> --out <repo>/.scratch/standards/<context>.md` with flags derived from the context's `layout.md`:
- `--language` from each `standards[].language`; always pass it, without it the resolver loads no language rules. A language whose preset is in neither the shipped catalog nor the machine Library has no `languages/<language>` entry in the resolver's `sources`: skip it, do not error, and name it in your report as a skipped language (a path source for it still loads through `--standards`).
- `standards[].source` is `preset` (no flag) or a path: a `standards[].source` that is a path goes to `--standards`.
- `--design` from the `design` entries by name (the resolver looks them up under `design/`); a path-valued `design` entry goes to `--standards` too.
- `--guideline` from each `guidelines` entry by name (the resolver looks them up under `guidelines/`); a name not on this machine lands in `missing`, so mention it in the report.

That output path is the `rules` path. The rules file under `.scratch/standards` is never staged or committed. Review readers and worktree subagents get only this file, never the raw presets, the Library or `~/.anvil`. The resolver's JSON lists `missing`: entries not on this machine are skipped with a note and are not an error; mention them in the report. Only a real resolver error stops the run: say why and stop.

Call the Skill tool with "implementer", with the brief it describes: ticket reference (or the described work and a slug), repo path, config root (the folder holding `docs/agents/`), base ref, the `rules` path, the isolation and verify just settled (`current` when the user asked for the current branch), and your `<name>` under work tracking. It isolates, builds test-first, commits and does the work tracking; it is the one source for those steps (ADR 0004). Do not restate them here, and never paste them as text for a subagent.

When it reports `blocked: <id>`, ask the user its question. Under work tracking, record the reply with "answer". Then call "implementer" again with the same brief plus the answer; it resumes on the same branch.

## 5. Review

1. Call the Skill tool with "code-review" on the work, giving it the same `rules` path as the implementer's brief as its standards file, and the ticket as its spec when the work is a ticket of a larger spec (the rest of the spec is not built yet).
2. Note that a review whose only findings are `judgement` ones ends the loop. Only `hard` findings from presets and findings against the ticket send the implementer back: call "implementer" again with the same brief plus those findings; it fixes them and commits on top as a separate commit. `judgement` findings never re-dispatch: list them in the status report.
3. Report the branch, the base, the commits, the verify result, the `judgement` findings, any finding left unfixed and why, and any acceptance criterion not met. Do not merge, and do not push unless asked.

## 6. Spec mode

A spec reference (not a ticket) is the input. The goal: every ticket done and merged on its repo's integration branch. Pass context pointers only (ticket reference, branch, base); never repeat ticket text to a subagent.

You orchestrate; you never do hands-on work. Building, debugging, resolving conflicts, and reading or running a branch to check it all go to a fresh subagent (an implementer, a merger, or a checker), so your context lasts the whole spec. `code-review` is the one exception: it runs here because it starts its own reviewers.

1. **Read the graph.** Fetch the spec and expand it to its tickets as `/anvil:pr` step 1 does. For each ticket keep `repo`, `kind`, status and `blocked_by` with edge types. Skip tickets already done. No ticket: stop.
2. **Integration branches.** Before any implementer starts, in every repo that has tickets, create `integration/<spec>` from that repo's base branch (`git -C <repo> branch integration/<spec> <base>`); reuse it when it exists. Stop on a dirty tree under `branch` isolation. In the same pass, settle each repo's verify command: where `layout.md` has none, detect and confirm one with the user once, as section 3 does, and put it in every brief for that repo. Never let an implementer or merger improvise its own. Also build the `rules` paths as section 4 says: one rules file per context, so a repo with several contexts gets several, and each brief names the `rules` path of the context its ticket touches.
3. **Frontier.** A ticket is on the frontier when it is `kind: agent`, not done, and each blocker is satisfied:
   - `merge`: the upstream ticket is merged into its repo's integration branch.
   - `snapshot` / `release`: the upstream is merged, and the user has confirmed the artifact and the version to pin. Ask once per edge, name the artifact, and pin that version in the downstream ticket's brief.
   - `kind: human` tickets are never dispatched. A human ticket stays open until the user says it is done; its dependents stay blocked. List them as "waiting on you" (reference, title, manual steps) at every status report and in the final summary. Only after the user says it is done, mark it done through the adapter's "move status" (or close operation) so dependents unblock.
   - `after`, `related` and `ships_with` never block.
   - Order: with the optional operation "frontier order", dispatch the frontier in the order that operation returns; a frontier ticket it omits goes last.
   - Shared files: when two frontier tickets of one repo list the same path in `touches`, or the spec names a file both change, dispatch only the first in that order; the other waits until it is merged. Parallel worktrees do not prevent such collisions; they only postpone them to merge time. Under section 7's review loop, "claim without overlap" does this instead.
4. **Dispatch.** One implementer subagent per frontier ticket, in the background. Its brief is the one the `anvil:implementer` skill describes: the ticket reference, its repo path, the config root (the folder holding `docs/agents/`), the integration branch to base on, the `rules` path of the ticket's context, its own `<name>` under work tracking, and any pinned version. Tell it to run that skill (model-invocable; never this skill, which is user-only). It merges the integration branch tip into its branch before reporting; it does not review and does not merge. If it is refused, do not paste the steps or work around it: report the ticket as blocked and go on with the rest of the frontier (ADR 0004). If it reports `blocked: <id>` with a question, keep the question for the next status report (step 6). A **re-dispatch** sends a new implementer to the same ticket with the same brief, the same `<name>`, and the findings, the answer or the conflict that caused it. The brief holds those fields and nothing else: no restated steps, no git commands. In particular, do not tell the implementer to check out the integration branch; it branches from the ref. A report that lacks the branch, the commits or the verify result is not a report: send a checker subagent to read the branch (`git log`, verify) before step 5, and say so at the next status report. Use `isolation` from `layout.md`:
   - `worktree`: all frontier tickets of a repo run in parallel.
   - `branch`: one ticket at a time per repo, refusing a dirty tree; verify in step 5 runs on the integration branch only when no ticket branch is checked out in that repo.
   - Repos run in parallel either way.
   - When the harness cannot run sub-agents in parallel, dispatch Implementers one at a time per the capability map's serial fallback; the `worktree`/`branch` choice then applies to each ticket in turn.
5. **Review, merge and close.** When an implementer reports:
   - **Review.** Run `code-review` (Skill tool) here, not in a subagent, on `ticket/<id>` since its base, with the same `rules` path as the implementer's brief. Give it the ticket as its spec, never the spec itself: checked against the whole spec, every ticket not built yet reads as a missing requirement, and the review-and-fix loop never ends. The author never reviews its own work (ADR 0004). Run it to the end: both of its reviewers report before you act on anything else. A hand-back that arrives meanwhile waits its turn; review one ticket at a time. Never replace it with your own reading of the diff, and never skip it because a ticket is small. If `code-review` cannot run, the ticket is blocked, not merged. Only `hard` findings from presets and findings against the ticket re-dispatch (step 4) and count toward the round cap; `judgement` findings never do: list them at the next status report and in the summary. After a fix, do not run `code-review` again: a checker subagent confirms each fixed finding and runs verify. After 2 rounds that still leave such findings, the ticket is blocked: report it with the last findings and keep its dependents blocked. Under the review loop, section 7 records this review as the verdict instead.
   - **Untracked checks.** When the report names checks that skipped or could not run in the worktree because they need untracked material (gitignored fixtures, a local database, credentials), they do not count as passing. A checker subagent runs them in the main checkout with `ticket/<id>` checked out, only when that checkout is clean, and switches it back afterwards. When it is not clean, list the ticket as waiting on you.
   - **Merge.** A merger subagent merges the reviewed `ticket/<id>` into `integration/<spec>` in that repo, and the verify command runs there. It works in a temporary worktree of `integration/<spec>` outside the repo folder, removed afterwards, and never touches the main checkout. If the integration branch is already checked out in a worktree, it uses that one instead. On a conflict it does not resolve anything: abort the merge and re-dispatch with the conflict. When the implementer says its resolution changed lines of its ticket's own work, review again before merging.
   - **Close.** Right after the merge, mark the ticket done through the adapter's "move status" so dependents unblock; under work tracking, then "finish" its claim. A ticket that fails or leaves an acceptance criterion unmet is not merged: report it and keep its dependents blocked.
6. **Repeat.** Recompute the frontier after each merge and dispatch the new tickets. At each status report show done, running, blocked and waiting-on-you, and ask the user every question a `blocked: <id>` implementer left; on an answer, re-dispatch (step 4) with it. With the optional operation "spec rollup", take the done, open, blocked and per-status counts from it instead of counting by hand; running and waiting-on-you still come from the run. Stop when nothing is runnable: either all agent tickets are done, or only human or unconfirmed `snapshot`/`release` edges remain; then ask the user. Under work tracking, do not finish or go to step 7 while an ask is open (section 7).
7. **Review.** When all tickets are done, once per repo run `code-review` (Skill tool, here as in step 5) against its integration branch, for what spans tickets, run to the end as in step 5 even when the tickets touch disjoint files. This review, and only this one, gets the whole spec; it gets the same `rules` path (of each context the repo's tickets touched), and the same policy decides which findings are fixed: only `hard` findings from presets and findings against the spec. List the `judgement` findings in the summary. Fix the findings that policy selects in one fresh implementer subagent, then a checker subagent confirms each fixed finding and runs verify; no second `code-review`. Open no PRs here, never merge and never push: step 9 hands that to the user's `/anvil:pr`.
8. **Clean up.** In the repo that owns each, remove its worktree (`git -C <repo> worktree remove .worktrees/<id>`). Keep the `ticket/<id>` branches: `git branch -d` refuses them, because they are merged into the integration branch, not into the checked-out one, and forcing a delete is the user's call. Keep the integration branches too (`/anvil:pr` opens its PRs from them).
9. **Summary.** Per repo: integration branch, tickets merged, and the `ticket/<id>` branches left to delete once the integration branch is merged. Then tickets waiting on the user, tickets not done and why, and any unmet acceptance criteria. End by recommending that the user open the PRs by running `/anvil:pr <spec ref>` (Codex: `$anvil:pr <spec ref>`), shown in a code block with the spec reference filled in. That skill is user-only: do not ask whether to run it, invoke it, or dispatch it to an agent.

## 7. Work tracking

Only when `docs/agents/work-tracking.md` exists; otherwise nothing here applies. Use its operations by name, with one agent identity `<name>` for the whole run (in spec mode, the dispatcher gives each implementer its own).

- **Implementer side.** Claim, heartbeat, checkpoint, blocked, submit and failure handling are written in the `implementer` skill (ADR 0004); this section covers only the dispatcher side. Give each implementer its own `<name>`, and keep that `<name>` for every re-dispatch on the same ticket: its plain "claim" then renews its own lease, live or stale, with no takeover.
- **Spec mode.** A `blocked: <id>` ticket does not stop the rest of the frontier. Surface every open ask at each status report, and do not finish while one is open. Once the user answers (the "answer" operation), re-dispatch on that ticket under the same `<name>`; the implementer then records a "checkpoint" with the blocker cleared. "takeover" (`--steal`) is only for a claim held by another identity, such as a stale claim found at step 1 from an earlier run: never a fresh claim there.
- **Review loop (spec mode).** Only when the project's work-tracking copy has the optional operations "claim without overlap", "submit" and "review verdict" and the Board allows them (their gating); otherwise skip this bullet and keep step 5 as written.
  - Dispatch: claim each ticket with "claim without overlap", giving the implementer its own `<name>`. If the ticket returned is not on the frontier from step 3, "release" it. When nothing is claimable, wait for a running ticket to finish.
  - Implementer: submits before reporting, as the `implementer` skill says.
  - Verdict: step 5's pre-merge review is the review the Board records, under the orchestrator's own `<name>` (never an implementer's). A failed review (code-review findings, verify fails, a ticket check fails, or an acceptance criterion is unmet): record request-changes with the findings and re-dispatch per "review verdict", same `<name>`. The Board's `max_attempts` replaces step 5's 2-round cap; a Board without that rule keeps the 2-round cap. After the merge into `integration/<spec>` and a passing verify there, record approval instead of step 5's "move status" and "finish". A `needs_human` result is reported at each status report and in the summary, and not re-dispatched.
