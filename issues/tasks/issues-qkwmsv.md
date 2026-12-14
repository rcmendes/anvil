---
title: specify and decompose overwrite an existing .scratch README.md without reading it
status: done
key: ISSUES-8
resolution: completed
type: bug
priority: medium
parent: issues-n97jj5
repository: anvil
reporter: rodrigomendes
source_key: bedrock:readme-overwrite
created_at: 2026-12-10T18:28:19.009003Z
updated_at: 2026-12-10T18:38:17.383436Z
resolved_at: 2026-12-10T18:38:17.383436Z
---

Seen in the first live decompose run: the generated `.scratch/<feature>/README.md` replaced an existing file unread.

## Acceptance criteria
- [ ] Skill reads the README first and keeps hand-written content or asks
- [ ] Regenerated table is the only part rewritten