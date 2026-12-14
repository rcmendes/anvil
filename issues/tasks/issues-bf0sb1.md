---
title: Check the GitHub adapter's fallback for a gh without --parent
status: done
key: ISSUES-13
resolution: completed
type: task
priority: low
parent: issues-ms9zrt
repository: anvil
reporter: rodrigomendes
source_key: bedrock:old-gh
created_at: 2026-12-10T18:28:19.684614Z
updated_at: 2026-12-10T20:06:49.899422Z
resolved_at: 2026-12-10T20:06:49.899422Z
---

The adapter describes body-line fallbacks for `Parent:` and `Blocked by:`. Only gh 2.106 was available.

## Acceptance criteria
- [ ] Fallback exercised with an older gh, or removed from the adapter
- [ ] Adapter says which gh version introduced --parent and --blocked-by