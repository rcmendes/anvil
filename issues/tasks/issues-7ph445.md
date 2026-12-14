---
title: Fix three decompose quiz findings from the ISSUES-20 test
status: done
key: ISSUES-28
resolution: completed
type: task
priority: low
parent: issues-awf5vy
repository: anvil
reporter: rodrigomendes
created_at: 2026-12-10T19:39:45.319634Z
updated_at: 2026-12-10T21:12:52.109204Z
resolved_at: 2026-12-10T21:12:52.109204Z
---

Found while testing decompose's quiz (see ISSUES-20 comments).

1. Turn 1 claimed there were no story files although .scratch/<feature>/stories/ had three. Likely the run lacked Glob, but decompose should list the stories folder explicitly instead of relying on one tool.
2. The quiz did not separately ask 'does each ticket depend only on tickets that gate it' (skill step 6 lists it as one of three questions).
3. parent and delivers use story file names (US-01-tag-a-note), not the front-matter id (US-01). That is what the local issue-tracker.md defines, but it reads oddly; decide which to keep.

## Acceptance criteria
- [ ] decompose reads the stories folder with an explicit listing
- [ ] The quiz asks the three questions from step 6 separately
- [ ] The story-id format is decided and consistent between decompose and local.md