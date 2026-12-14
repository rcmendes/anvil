---
title: Update the GitLab adapter for single-file specs
status: done
key: ISSUES-46
resolution: completed
type: task
priority: medium
links:
- type: blocks
  target: issues-34v86e
parent: issues-46c0vz
repository: anvil
reporter: rodrigomendes
created_at: 2026-12-11T12:51:22.464511Z
updated_at: 2026-12-11T12:55:33.976115Z
resolved_at: 2026-12-11T12:55:33.976115Z
---

Update skills/setup/trackers/gitlab.md the same way as the GitHub adapter.

- The spec issue body holds the stories; tickets are the only child issues.
- Record the issue description size limit (verify the current number first).
- Confirm Markdown passes through unchanged.

The README says this adapter was written from the glab docs and never tested, so say so in the PR.

## Acceptance criteria
- [ ] gitlab.md describes inline stories and ticket children only
- [ ] The body limit is documented
- [ ] The PR states whether it was run against a real GitLab project