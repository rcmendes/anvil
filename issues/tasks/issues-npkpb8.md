---
title: Convert the six repos' files to Bedrock
status: done
key: ISSUES-73
resolution: completed
type: task
priority: medium
labels:
- edge:merge
- kind:human
links:
- type: blocks
  target: issues-j1gb6h
- type: blocks
  target: issues-m98rg5
parent: issues-zeppha
repository: anvil
reporter: rodrigomendes
source_key: bedrock:bedrock-over-orbit:13-convert-repo-files
created_at: 2026-12-11T18:41:05.507936Z
updated_at: 2026-12-12T00:58:58.224592Z
resolved_at: 2026-12-12T00:58:58.224592Z
---

Repo: bedrock
Kind: human
Parent: US-27
Blocked by: ISSUES-61 (merge), ISSUES-72 (merge)

## What to build
In atlas, koinkids, lumiquo, exatiq, eztally and teramigo-hub: remove Orbit's overlay skills and the ORBIT MATTPOCOCK block, keep the generic Orbit instructions block, and run `/bedrock:setup`. The repo's own docs stay untouched. One commit per repo on a local chore/bedrock-conversion branch; nothing pushed.

## Why human
Edits six repos outside the bedrock repo and runs Bedrock setup interactively in each.

## Manual steps
- [ ] Delete Orbit-marked overlay skill files (atlas, lumiquo, eztally)
- [ ] Remove the ORBIT MATTPOCOCK block, keep ORBIT INTEGRATION
- [ ] Run `/bedrock:setup` and review each diff
- [ ] Commit on a local chore/bedrock-conversion branch; do not push

## Acceptance criteria
- [ ] No converted repo has Orbit overlay skills or an ORBIT MATTPOCOCK block.
- [ ] Each has Bedrock's setup files and its tracker file has the four stock headings.
- [ ] Each has one local chore/bedrock-conversion commit; nothing was pushed.
