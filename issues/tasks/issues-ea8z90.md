---
title: 'implement: ticket mode'
status: done
key: ISSUES-32
resolution: completed
type: task
priority: medium
links:
- type: blocks
  target: issues-x70drh
parent: issues-8zc0mf
repository: anvil
reporter: rodrigomendes
source_key: bedrock:implement:ticket-mode
created_at: 2026-12-10T20:45:43.283449Z
updated_at: 2026-12-10T20:51:23.107242Z
resolved_at: 2026-12-10T20:51:23.107242Z
---

## What to build
`skills/implement/SKILL.md`: given a ticket reference or plain conversation, build that one piece of work. Based on Pocock's `implement` (credit MIT at the top).

## Acceptance criteria
- [ ] Fetches the ticket (and its spec) through `issue-tracker.md` and states its title; asks when the reference is ambiguous or could be a spec.
- [ ] Follows the configured isolation: a worktree at `<repo>/.worktrees/<id>` or a new `ticket/<id>` branch, started from the current HEAD (the integration branch when called from spec mode), naming the base it used. The current branch is used only when the user asks for it in words.
- [ ] With no `isolation` in `layout.md`, asks the four-option first-run question; "don't ask again" adds only the `isolation:` line, shown first, with the "everyone in this repo" warning.
- [ ] Calls `tdd`; runs the context's verify command, or detects one, confirms it once and suggests re-running setup when `verify` is missing.
- [ ] Commits, then calls `code-review` and commits fixes on top, as Pocock's `implement`.
- [ ] Refuses `kind: human` tickets and says why.