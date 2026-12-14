---
title: Define the standards file format, the layout.md keys and the decisions file
status: done
key: ISSUES-50
resolution: completed
type: task
priority: medium
parent: issues-twexeb
repository: anvil
reporter: rodrigomendes
created_at: 2026-12-11T13:17:27.244721Z
updated_at: 2026-12-11T13:29:34.533229Z
resolved_at: 2026-12-11T13:29:34.533229Z
---

Decisions are in the comment on ISSUES-39 and ADR 0003. Write the shared reference for the standards-review skill.

- Rule format: stable id, one-sentence rule, why, severity hard|judgement, optional source and per-language example.
- Design profile shape (language-agnostic).
- layout.md keys: `standards` (language, source preset|path, mode extend|replace) and `design`, per context with a workspace fallback; behaviour when absent.
- docs/agents/standards-decisions.md entry format (rule id, file, date, reason) and the override form in a custom standards file.

## Acceptance criteria
- [ ] One reference file defines all of the above and nothing is defined twice
- [ ] A worked example of a custom file overriding a preset rule by id
- [ ] The layout.md schema mention in setup docs is updated