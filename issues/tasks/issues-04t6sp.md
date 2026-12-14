---
title: Add /bedrock:ask, a router over Bedrock and stock skills
status: done
key: ISSUES-70
resolution: completed
type: task
priority: medium
labels:
- edge:merge
- kind:agent
links:
- type: blocks
  target: issues-1snzcf
- type: blocks
  target: issues-d4n5zs
parent: issues-zeppha
repository: anvil
reporter: rodrigomendes
source_key: bedrock:bedrock-over-orbit:10-ask
created_at: 2026-12-11T18:41:03.246526Z
updated_at: 2026-12-11T18:56:19.461462Z
resolved_at: 2026-12-11T18:56:19.461462Z
---

Repo: bedrock
Kind: agent
Parent: US-20
Delivers: US-21, US-22, US-23
Blocked by: ISSUES-64 (merge), ISSUES-69 (merge)

## What to build
A new user-invoked skill, adapted from the stock `ask-matt` with the MIT notice. It shows Bedrock's flow (setup, boot, grill, prototype detour, specify, decompose, implement, standards review, ship, retro) and where a Bedrock skill replaces a stock one; routes wayfinder to specify and triage and diagnosing-bugs to implement; points at `/ask-matt` for the standalone skills, vocabulary skills and phase boundaries. It names setup when the layout file is missing, and given a *spec* it suggests the next step from the *spec*'s progress. No other state is read.

## Acceptance criteria
- [ ] With no layout file, ask names `/bedrock:setup` as the next step.
- [ ] Given a *spec* with no tickets, an open *frontier*, or all tickets done, it suggests decompose, implement, or ship then retro.
- [ ] It lists each replacement (setup, grill, specify, decompose, implement, ship) and the rerouted on-ramps, and points at `/ask-matt` for the rest.
