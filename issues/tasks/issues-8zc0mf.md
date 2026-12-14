---
title: Add /bedrock:implement with isolation and optional work tracking
status: done
key: ISSUES-29
resolution: completed
type: epic
priority: medium
repository: anvil
reporter: rodrigomendes
source_key: bedrock:implement:epic
created_at: 2026-12-10T20:45:43.216232Z
updated_at: 2026-12-10T20:54:18.996659Z
resolved_at: 2026-12-10T20:54:18.996659Z
---

Bedrock has no implement skill: Pocock's `implement-spec` assumes one repo, one integration branch and one PR, and knows nothing of bedrock's ticket kinds or edge types. Settled in a grilling session on 2026-12-10; terms are in `GLOSSARY.md`, the one-skill decision in `docs/adr/0001-implement-has-ticket-and-spec-modes.md`.

## Decisions

- One skill, `/bedrock:implement`. A ticket reference or plain conversation runs **ticket mode**; a spec reference runs **spec mode**; an ambiguous one is asked about. Spec mode starts one implementer subagent per ticket, which runs the same skill in ticket mode with only the ticket reference as its brief.
- Multi-repo in v1: one integration branch per repo (`integration/<spec>`), never base a ticket on another repo's branch, one draft PR per repo cross-linked under "Related PRs", cleanup in the repo that owns each worktree.
- **Isolation** in `docs/agents/layout.md`: `isolation: worktree | branch`, default `worktree`, one value per workspace. `worktree` = `<repo>/.worktrees/<id>` on `ticket/<id>`; `branch` = a new `ticket/<id>` branch in the same checkout, one ticket at a time per repo, refusing to start on a dirty tree. The current branch is never an isolation: it is a one-run override the user asks for in words.
- **Verify command** per context in `layout.md` (`verify:`), detected by setup and confirmed by the user.
- `kind: human` tickets are never given to an agent; they are listed as waiting on the user and their dependents stay blocked. `merge` edges wait for the upstream merge into its integration branch. `snapshot` and `release` edges stop and ask the user to confirm the artifact is published and give the version to pin; v1 never builds or publishes.
- **Work tracking** is optional, like Pocock's triage labels: setup writes `docs/agents/work-tracking.md` only when the tracker is `orbit`, `orbit` is on PATH, `orbit capabilities --json` is ok with `lease`, and the user accepts. Missing file = skipped silently. v1 covers claim + heartbeat, checkpoint after each tdd cycle with `@<sha>`, ask/answer, and takeover with `--steal`; no submit/review (Pocock's final `code-review` stays the only review). A failing Orbit call turns work tracking off for the rest of the run, said once.
- Older `layout.md` without `isolation`: ask on first run (worktree + don't ask again [recommended], worktree once, new branch + don't ask again, new branch once). "Don't ask again" adds only the `isolation:` line to `layout.md`, shown first, warning it applies to everyone in the repo; otherwise only setup writes `layout.md`. Missing `verify`: detect, confirm at run start, suggest re-running setup.