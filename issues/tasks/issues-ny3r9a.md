---
title: 'implement: spec mode across repos, honoring kinds and edge types'
status: done
key: ISSUES-33
resolution: completed
type: task
priority: medium
links:
- type: blocks
  target: issues-x70drh
- type: blocks
  target: issues-ea8z90
parent: issues-8zc0mf
repository: anvil
reporter: rodrigomendes
source_key: bedrock:implement:spec-mode
created_at: 2026-12-10T20:45:43.306130Z
updated_at: 2026-12-10T20:51:52.211690Z
resolved_at: 2026-12-10T20:51:52.211690Z
---

## What to build
The orchestration half of `/bedrock:implement`, after Pocock's `implement-spec`: read the ticket graph, work the frontier with one implementer subagent per ticket (ticket mode, ticket reference only), merge, repeat, review, open PRs, clean up.

## Acceptance criteria
- [ ] Creates `integration/<spec>` in every repo that has tickets, from that repo's base branch, before any implementer starts.
- [ ] Frontier = tickets whose blockers are satisfied: `merge` edges after the upstream merge into its integration branch; `snapshot`/`release` edges only after the user confirms the artifact and the version to pin.
- [ ] `kind: human` tickets are never dispatched; they are listed as waiting on the user at every checkpoint and in the summary, and their dependents stay blocked.
- [ ] `isolation: worktree` runs frontier tickets in parallel; `branch` runs one at a time per repo and refuses a dirty tree. Repos run in parallel either way.
- [ ] Each ticket is closed through the adapter right after its merge, so dependents unblock.
- [ ] When all tickets are done: stock `code-review` and `pr` once per repo against its integration branch, one draft PR per repo, each listing the others under "Related PRs".
- [ ] Cleans up each worktree and `ticket/<id>` branch in the repo that owns it.