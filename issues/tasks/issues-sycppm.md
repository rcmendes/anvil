---
title: Add evidence-backed change walkthroughs
status: done
key: ISSUES-76
resolution: completed
type: task
priority: medium
checkpoint:
  by: rodrigomendes
  at: 2026-12-12T02:08:46.805047Z
  progress: Implementation committed and pushed. PR 28 opened against main after merging current main and resolving the CONTRIBUTING.md test-command conflict.
  next: Wait for review/merge. After merge, run orbit done and remove the worktree.
repository: anvil
reporter: rodrigomendes
source_key: bedrock:walkthrough:v1
created_at: 2026-12-12T00:28:40.469593Z
updated_at: 2026-12-12T02:10:12.668194Z
resolved_at: 2026-12-12T02:10:12.668194Z
---

Implement the approved /bedrock:walkthrough design: ticket/spec intake through tracker adapters; local committed Git and GitHub PR evidence; pinned base/head per repository; Observed/Inferred/Unknown claims and connections; independent flows; explicit gaps and omissions; Markdown in conversation by default; --export asks destination unless supplied; optional self-contained interactive HTML; models/raw evidence only on separate request. No automatic publication, commits, overwrites, graph edits, review verdicts or deployment claims. Small tested helpers, no state database. Include ask routing, documentation and scratch single/multi-repo validation. Keep provenance explicit and do not copy unlicensed downloaded implementation. Follow-ups separately track explicit-path commit safety, ship helper assessment and Atlas discovery assessment.