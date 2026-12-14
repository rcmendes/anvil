---
title: 'Setup: detect Orbit and write the optional work-tracking.md'
status: done
key: ISSUES-31
resolution: completed
type: task
priority: medium
parent: issues-8zc0mf
repository: anvil
reporter: rodrigomendes
source_key: bedrock:implement:setup-work-tracking
created_at: 2026-12-10T20:45:43.261517Z
updated_at: 2026-12-10T20:49:58.107124Z
resolved_at: 2026-12-10T20:49:58.107124Z
---

## What to build
A tracker-neutral optional file, `docs/agents/work-tracking.md`, written by setup only when the tracker supports work tracking and the user opts in. v1 ships one source: `skills/setup/trackers/orbit.work-tracking.md`. Mirrors how Pocock's setup handles triage labels.

## Acceptance criteria
- [ ] Setup offers work tracking only when the tracker is `orbit`, `orbit` is on PATH, and `orbit capabilities --json` returns ok with `lease`; otherwise the section is skipped without a word.
- [ ] The offer is one question, recommended yes.
- [ ] `orbit.work-tracking.md` defines named operations: claim (with and without `--worktree --base`), heartbeat, checkpoint (`--progress "... @<sha>" --next`, `--blocker`, `--clear-blocker`), ask, answer, takeover (`claim --steal`, verify `git status`/`git log`, `git worktree prune` when the folder is gone, never reset a dirty tree).
- [ ] Setup copies it verbatim to `docs/agents/work-tracking.md`; the `## Agent skills` block points at it.
- [ ] The file name and operation names say nothing Orbit-specific, so another tracker can ship its own later.