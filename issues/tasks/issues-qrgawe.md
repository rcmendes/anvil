---
title: 'Add bedrock:grill: wrapper that reads layout.md then runs grilling and domain-modeling'
status: done
key: ISSUES-7
resolution: completed
type: task
priority: medium
links:
- type: blocks
  target: issues-b9mbyf
parent: issues-n97jj5
repository: anvil
reporter: rodrigomendes
source_key: bedrock:grill
created_at: 2026-12-10T18:28:18.767769Z
updated_at: 2026-12-10T18:35:51.055657Z
resolved_at: 2026-12-10T18:35:51.055657Z
---

Thin wrapper over Pocock's `grilling` and `domain-modeling`; no copied text. Name continues kinetic's `grill`.

## Acceptance criteria
- [ ] Reads layout.md and GLOSSARY-MAP.md before interviewing
- [ ] Glossary terms and ADRs land in the right repo's folders
- [ ] Does not duplicate Pocock's interview rules