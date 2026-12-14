---
title: Move the six profiled Boards to the standard workflow
status: done
key: ISSUES-72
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
source_key: bedrock:bedrock-over-orbit:12-convert-profiled-boards
created_at: 2026-12-11T18:41:04.996394Z
updated_at: 2026-12-12T00:38:35.462221Z
resolved_at: 2026-12-12T00:38:35.462221Z
---

Repo: bedrock
Kind: human
Parent: US-25
Delivers: US-26
Blocked by: ISSUES-61 (merge)

## What to build
Move atlas, koinkids, lumiquo, exatiq, eztally and teramigo-hub off the mattpocock profile's workflow through the Orbit CLI, never by editing issue files. Mapping: Triage to ready plus needs-triage; Needs Info to ready plus needs-info; Ready to ready; In Progress to in_progress; Done to done; Cancelled to cancelled, plus wontfix when the resolution was Won't Do. Lowercase variants map the same way. In-progress issues nobody holds (lumiquo, eztally) are released to ready with a comment.

## Why human
Runs on six Boards outside the bedrock repo; an agent can drive it from a session opened in each repo.

## Manual steps
- [ ] Record each Board's status counts and `orbit doctor` result
- [ ] Edit the Board config: remove the profile record; set a temporary workflow with old and standard statuses and one temporary transition per target
- [ ] Transition every issue by the mapping, adding labels where mapped
- [ ] Release unclaimed in-progress issues with a comment
- [ ] Remove the temporary workflow so the Board uses the standard template
- [ ] Run `orbit doctor` until healthy; record after counts in a verification note in bedrock

## Acceptance criteria
- [ ] All six Boards report healthy in `orbit doctor`, with no profile record and no custom workflow.
- [ ] Every issue's status follows the mapping; before and after counts are recorded.
- [ ] No lumiquo or eztally issue is in_progress without a claim; each released issue has a release comment.
