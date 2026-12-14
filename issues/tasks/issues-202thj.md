---
title: Update Orbit and other adapters for single-file specs; rename 'create slice parent'
status: done
key: ISSUES-49
resolution: completed
type: task
priority: low
repository: anvil
reporter: rodrigomendes
created_at: 2026-12-11T12:57:37.365790Z
updated_at: 2026-12-11T13:02:05.275453Z
resolved_at: 2026-12-11T13:02:05.275453Z
---

Follow-up from the ISSUES-40 code review.

- skills/setup/trackers/orbit.md and other.md still describe the old shape: the spec issue as a story-type slice parent with story children. Update them for inline stories and ticket-only children, and record a body limit (or none).
- The adapter operation "create slice parent" now creates the spec issue. Rename it (for example "create spec") across every adapter, specify, decompose and ship together, or decide to keep it and document why.
- Jira and Linear are covered by ISSUES-11 and ISSUES-12. Orbit Markdown rendering is ORBIT-224.

## Acceptance criteria
- [ ] orbit.md and other.md describe inline stories and ticket children only
- [ ] The operation name is consistent in every adapter and skill
- [ ] Each adapter records a Body limit line in the agreed format