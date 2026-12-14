---
title: Add CODING_STANDARDS.md so the code-review Standards axis has a documented source
status: done
key: ISSUES-37
resolution: completed
type: task
priority: low
repository: anvil
reporter: rodrigomendes
created_at: 2026-12-11T02:48:49.062602Z
updated_at: 2026-12-11T02:54:55.852616Z
resolved_at: 2026-12-11T02:54:55.852616Z
---

code-review's Standards axis looks for CODING_STANDARDS.md and finds nothing in this repo, so it only applies the generic smell baseline. Bedrock's skills are prose (SKILL.md), so the standards should say how a skill is written: wrapper skills add no rules of their own, step numbering, description format, when to point at Pocock's skills.

## Acceptance criteria
- [ ] CODING_STANDARDS.md exists at the repo root
- [ ] It covers how bedrock SKILL.md files are written and what a wrapper may add
- [ ] A code-review run on a skills change cites it