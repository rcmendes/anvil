---
title: Orbit tracker file answers the stock skills
status: done
key: ISSUES-61
resolution: completed
type: task
priority: medium
labels:
- kind:agent
parent: issues-zeppha
repository: anvil
reporter: rodrigomendes
source_key: bedrock:bedrock-over-orbit:01-tracker-contract
created_at: 2026-12-11T18:40:59.796001Z
updated_at: 2026-12-11T18:47:34.515443Z
resolved_at: 2026-12-11T18:47:34.515443Z
---

Repo: bedrock
Kind: agent
Parent: US-01
Delivers: US-02

## What to build
A Bedrock project on Orbit gets a tracker file that serves both Bedrock's skills and Pocock's stock skills. The Orbit adapter gains the four sections the stock skills look up by heading (Conventions, "publish to the issue tracker", "fetch the relevant ticket", Wayfinding operations), each written in terms of the adapter's existing operations, with triage roles as labels. Setup's re-run refresh offers these sections as a diff on projects that already have an older Orbit tracker file.

## Acceptance criteria
- [ ] A fresh `/bedrock:setup` with Orbit writes a tracker file containing the four headings verbatim.
- [ ] Stock `to-tickets` and `triage`, run headless against that project, create and label issues using those sections.
- [ ] A setup re-run on a project with the older Orbit tracker file shows the four sections as a diff and writes them only on yes, keeping the project's settings.
- [ ] The local-tracker results of setup are unchanged.
