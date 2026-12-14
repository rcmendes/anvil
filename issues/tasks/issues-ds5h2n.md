---
title: Find and fix the plugin-directory problem that `claude plugin validate` reports
status: done
key: ISSUES-17
resolution: completed
type: bug
priority: high
parent: issues-17rjn3
repository: anvil
reporter: rodrigomendes
source_key: bedrock:validate
created_at: 2026-12-10T18:28:20.335353Z
updated_at: 2026-12-10T18:58:08.016973Z
resolved_at: 2026-12-10T18:58:08.016973Z
---

After adding the author, validate passed but reported 'a problem the plugin directory refuses a submission for'. The detail was not read.

## Acceptance criteria
- [ ] `claude plugin validate .` shows no problems and no directory warnings