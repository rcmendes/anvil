---
title: Convert teramigo's kinetic Board and files to Bedrock
status: done
key: ISSUES-74
resolution: completed
type: task
priority: medium
labels:
- edge:merge
- kind:human
links:
- type: blocks
  target: issues-j1gb6h
parent: issues-zeppha
repository: anvil
reporter: rodrigomendes
source_key: bedrock:bedrock-over-orbit:14-convert-teramigo
created_at: 2026-12-11T18:41:06.093152Z
updated_at: 2026-12-12T01:01:24.458938Z
resolved_at: 2026-12-12T01:01:24.458938Z
---

Repo: bedrock
Kind: human
Parent: US-28
Blocked by: ISSUES-61 (merge)

## What to build
Move teramigo's Board from kinetic's profile to the standard workflow with the same CLI method, and run `/bedrock:setup` there. Mapping: todo to ready; running to ready with a release comment when nobody holds it; needs_decision to needs_human; blocked to todo; in_review to in_review; done, merged and released to done; done_with_concerns to done plus a concerns label; cancelled to cancelled. Kinetic run folders stay as a read-only archive.

## Why human
Runs on the teramigo project outside the bedrock repo.

## Manual steps
- [ ] Record status counts and `orbit doctor`
- [ ] Set a temporary workflow with kinetic and standard statuses, remove the profile record
- [ ] Transition every issue by the mapping
- [ ] Remove the temporary workflow; `orbit doctor` healthy; record counts
- [ ] Run `/bedrock:setup`; commit on a local chore/bedrock-conversion branch; do not push

## Acceptance criteria
- [ ] teramigo's Board reports healthy with no profile record and no custom workflow, and statuses follow the mapping.
- [ ] Bedrock's setup files are present on a local chore/bedrock-conversion commit; run folders untouched; nothing pushed.
