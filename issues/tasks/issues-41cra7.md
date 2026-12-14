---
title: 'Build /bedrock:standards-review: scopes, detection, ranked output, approval flow'
status: done
key: ISSUES-51
resolution: completed
type: task
priority: medium
links:
- type: blocks
  target: issues-7cn4n5
parent: issues-twexeb
repository: anvil
reporter: rodrigomendes
created_at: 2026-12-11T13:17:27.372772Z
updated_at: 2026-12-11T13:34:28.928183Z
resolved_at: 2026-12-11T13:34:28.928183Z
---

Decisions are in the comment on ISSUES-39 and ADR 0003. The skill itself.

- Scope: the change by default (branch vs default branch plus uncommitted); a ref or paths; `all` (optionally narrowed to a context or folder) with a size warning first, the top ~30 ranked findings in the report and the full list in a file.
- Detect languages by changed-file extension; load presets and custom files per the layout.md keys; list skipped languages.
- Output: structured list (rule id, file, quoted lines, severity, profile) and a ranked list (severity, spread, cost to fix, reason shown) with a recommended fix per finding.
- Approval: approve or reject each finding; approved ones become tickets through the tracker adapter; one batched question for rejections (not now / remember here / never for this rule). Never edits code.
- Read docs/agents/standards-decisions.md before ranking.

## Acceptance criteria
- [ ] Runs in each of the three scopes
- [ ] Both lists produced; approved findings filed as tickets
- [ ] Rejections handled as designed; a remembered rejection is not raised again
- [ ] Follows CODING_STANDARDS.md