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

Two modes: ticket mode (sections 1-5, build steps in the `implementer` skill) builds one ticket; spec mode (section 6, in `spec-mode.md`) orchestrates a whole spec across its tickets and repos. When `docs/agents/work-tracking.md` exists, both modes also follow section 7; when it is absent, ignore section 7 entirely.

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

Only when the input is a spec (not a ticket), read [spec-mode.md](spec-mode.md) and follow it: it orchestrates the whole spec across its tickets and repos. In ticket mode do not read it.

## 7. Work tracking

Only when `docs/agents/work-tracking.md` exists; otherwise nothing here applies. Use its operations by name, with one agent identity `<name>` for the whole run (in spec mode, the dispatcher gives each implementer its own).

- **Implementer side.** Claim, heartbeat, checkpoint, blocked, submit and failure handling are written in the `implementer` skill (ADR 0004); this section covers only the dispatcher side. Give each implementer its own `<name>`, and keep that `<name>` for every re-dispatch on the same ticket: its plain "claim" then renews its own lease, live or stale, with no takeover.
- **Spec mode.** A `blocked: <id>` ticket does not stop the rest of the frontier. Surface every open ask at each status report, and do not finish while one is open. Once the user answers (the "answer" operation), re-dispatch on that ticket under the same `<name>`; the implementer then records a "checkpoint" with the blocker cleared. "takeover" (`--steal`) is only for a claim held by another identity, such as a stale claim found at step 1 from an earlier run: never a fresh claim there.
- **Review loop (spec mode).** Only when the project's work-tracking copy has the optional operations "claim without overlap", "submit" and "review verdict" and the Board allows them (their gating); otherwise skip this bullet and keep step 5 as written.
  - Dispatch: claim each ticket with "claim without overlap", giving the implementer its own `<name>`. If the ticket returned is not on the frontier from step 3, "release" it. When nothing is claimable, wait for a running ticket to finish.
  - Implementer: submits before reporting, as the `implementer` skill says.
  - Verdict: step 5's pre-merge review is the review the Board records, under the orchestrator's own `<name>` (never an implementer's). A failed review (code-review findings, verify fails, a ticket check fails, or an acceptance criterion is unmet): record request-changes with the findings and re-dispatch per "review verdict", same `<name>`. The Board's `max_attempts` replaces step 5's 2-round cap; a Board without that rule keeps the 2-round cap. After the merge into `integration/<spec>` and a passing verify there, record approval instead of step 5's "move status" and "finish". A `needs_human` result is reported at each status report and in the summary, and not re-dispatched.
