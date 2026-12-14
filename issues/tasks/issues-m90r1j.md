---
title: Restrict implement commits to ticket-owned paths
status: done
key: ISSUES-77
resolution: completed
type: task
priority: medium
repository: anvil
reporter: rodrigomendes
source_key: bedrock:commit-safety:v1
created_at: 2026-12-12T00:28:51.440761Z
updated_at: 2026-12-12T00:57:05.204296Z
resolved_at: 2026-12-12T00:57:05.204296Z
---

Follow-up approved during walkthrough design. Strengthen implement commit instructions: inspect staged and unstaged changes, stage explicit ticket-owned paths, preserve unrelated work and follow repository commit conventions. Do not blindly stage tracked modifications. Verify on a scratch repository with unrelated tracked changes.