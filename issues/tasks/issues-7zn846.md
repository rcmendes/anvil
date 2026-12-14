---
title: Uninstall the kinetic plugin and mark the kinetic repo retired
status: done
key: ISSUES-75
resolution: completed
type: task
priority: medium
labels:
- edge:merge
- kind:human
links:
- type: blocks
  target: issues-1eprkp
- type: blocks
  target: issues-npkpb8
- type: blocks
  target: issues-sf8nz3
parent: issues-zeppha
repository: anvil
reporter: rodrigomendes
source_key: bedrock:bedrock-over-orbit:15-remove-kinetic
created_at: 2026-12-11T18:41:06.513286Z
updated_at: 2026-12-12T01:04:31.538318Z
resolved_at: 2026-12-12T01:04:31.538318Z
---

Repo: bedrock
Kind: human
Parent: US-29
Blocked by: ISSUES-71 (merge), ISSUES-73 (merge), ISSUES-74 (merge)

## What to build
After all seven conversions, uninstall the kinetic plugin so no session loads its skills, its second Orbit MCP server or its startup hook, and add a retirement notice pointing to Bedrock to the kinetic repo's README. Archiving the repo on GitHub is left to the **Bedrock maintainer**.

## Why human
Changes the owner's Claude environment and another repo.

## Manual steps
- [ ] List the plugin's skills, MCP server and hook before removal
- [ ] Uninstall the kinetic plugin
- [ ] Add the retirement notice to the kinetic README and commit locally

## Acceptance criteria
- [ ] The kinetic plugin is not installed and a new session loads no kinetic skill, MCP server or hook.
- [ ] The kinetic README carries a retirement notice pointing to Bedrock.
