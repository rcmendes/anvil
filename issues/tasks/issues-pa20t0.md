---
title: Port kinetic's ship skill to bedrock
status: done
key: ISSUES-27
resolution: completed
type: task
priority: medium
parent: issues-pe3sjj
repository: anvil
reporter: rodrigomendes
created_at: 2026-12-10T19:29:44.222161Z
updated_at: 2026-12-10T20:25:13.862897Z
resolved_at: 2026-12-10T20:25:13.862897Z
---

Per the ISSUES-14 decision table: port ship (cross-repo merge order, linked draft PRs, developer-oriented PR bodies) without run directories or state files. Pocock's pr covers a single body only.

## Acceptance criteria
- [ ] skills/ship exists and uses the tracker adapter operations, not a named tracker
- [ ] Orders merges across repos and links sibling PRs
- [ ] Exercised on two scratch repos