---
title: 'Setup: ask isolation, record a verify command per repo, gitignore .worktrees/'
status: done
key: ISSUES-30
resolution: completed
type: task
priority: medium
parent: issues-8zc0mf
repository: anvil
reporter: rodrigomendes
source_key: bedrock:implement:setup-isolation
created_at: 2026-12-10T20:45:43.240312Z
updated_at: 2026-12-10T20:49:46.368649Z
resolved_at: 2026-12-10T20:49:46.368649Z
---

## What to build
`/bedrock:setup` gains a section that asks the isolation question and records each context's verify command in `layout.md`, and offers to ignore `.worktrees/`. See the epic's decisions.

## Acceptance criteria
- [ ] Setup asks "worktrees (recommended) or new branches?" and says that `branch` runs a spec's tickets one at a time per repo.
- [ ] `layout.md` front matter carries `isolation: worktree | branch` and a `verify:` per context (top level for `single`).
- [ ] Setup detects each repo's likely verify command (package.json, Makefile, Gradle, Cargo, ...) and the user confirms or edits it.
- [ ] With `worktree`, setup offers to add `.worktrees/` to each repo's `.gitignore`, showing the diff first.
- [ ] Re-running setup on an older project shows the diff and adds the missing keys without rewriting the rest.