---
title: Improve walkthrough HTML navigation and multi-repository layout
status: done
key: ISSUES-81
resolution: completed
type: task
priority: medium
checkpoint:
  by: codex-walkthrough
  at: 2026-12-12T17:44:52.387038Z
  progress: Created PR https://github.com/rcmendes/bedrock/pull/31; 31 tests pass; standards and spec reviews completed; browser checks cover real Teramigo export and ten-repository layout.
  next: Await review and merge, then mark done.
repository: anvil
reporter: rodrigomendes
source_key: bedrock:walkthrough-html-ux:20261212
created_at: 2026-12-12T17:43:05.244905Z
updated_at: 2026-12-12T18:02:45.250649Z
resolved_at: 2026-12-12T18:02:45.250649Z
---

Improve the offline walkthrough HTML for reading, accessibility and multiple repositories.

Acceptance criteria:
- Preserve reading position and keep expanded-canvas focus within the workbench.
- Default narrow screens to readable, normally scrolling content.
- Put evidence before collapsible layout controls; announce filter results and clear filters on flow changes.
- Support direct links and browser Back for flow, step, view and filters.
- Resize repository lanes from the left without moving their cards.
- Present PR comparisons clearly for up to 10 repositories, including mobile layouts.
- Cover geometry and repository labels with tests and check a real two-PR export plus a synthetic 10-repository fixture.
