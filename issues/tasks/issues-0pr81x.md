---
title: Rewrite the Orbit tracker adapter for bedrock
status: done
key: ISSUES-10
resolution: completed
type: task
priority: medium
parent: issues-ms9zrt
repository: anvil
reporter: rodrigomendes
source_key: bedrock:orbit-adapter
created_at: 2026-12-10T18:28:19.273684Z
updated_at: 2026-12-10T19:08:13.662532Z
resolved_at: 2026-12-10T19:08:13.662532Z
---

Kinetic's adapter is built on kinetic's run state and cannot be copied. Map bedrock's operations onto the `orbit` CLI (add --parent, depend, label, comment, done).

## Acceptance criteria
- [ ] trackers/orbit.md covers every operation
- [ ] Stories and tickets round-trip through a scratch Board
- [ ] Source keys make retries safe