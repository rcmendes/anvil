---
title: Write the GitLab tracker adapter
status: done
key: ISSUES-9
resolution: completed
type: task
priority: medium
parent: issues-ms9zrt
checkpoint:
  by: claude
  at: 2026-12-10T19:26:43.434853Z
  progress: Wrote skills/setup/trackers/gitlab.md (all operations + Default names), listed gitlab in setup SKILL.md, updated READMEs. Uncommitted on main.
  next: Exercise against a scratch GitLab project (glab not installed here), then commit on a branch and orbit done
  blocker: glab not installed; no scratch GitLab project
repository: anvil
reporter: rodrigomendes
source_key: bedrock:gitlab
created_at: 2026-12-10T18:28:19.141131Z
updated_at: 2026-12-10T19:54:52.126891Z
resolved_at: 2026-12-10T19:54:52.126891Z
---

Based on the GitHub adapter, using `glab`. `setup` currently treats `gitlab` as `other`.

## Acceptance criteria
- [ ] trackers/gitlab.md covers every operation and the Default names block
- [ ] setup lists it as a supported tracker
- [ ] Exercised against a scratch project