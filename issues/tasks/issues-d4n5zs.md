---
title: Add /bedrock:retro scoped to one spec
status: done
key: ISSUES-69
resolution: completed
type: task
priority: medium
labels:
- edge:merge
- kind:agent
links:
- type: blocks
  target: issues-w1dfr6
- type: blocks
  target: issues-1snzcf
parent: issues-zeppha
repository: anvil
reporter: rodrigomendes
source_key: bedrock:bedrock-over-orbit:09-retro
created_at: 2026-12-11T18:41:02.699455Z
updated_at: 2026-12-11T18:52:32.783949Z
resolved_at: 2026-12-11T18:52:32.783949Z
---

Repo: bedrock
Kind: agent
Parent: US-16
Delivers: US-17, US-18, US-19
Blocked by: ISSUES-62 (merge), ISSUES-64 (merge)

## What to build
A new user-invoked skill, adapted from the stock `retro` with the MIT notice. Given a *spec*, it ranks environment improvements under the stock categories plus Spec and decomposition, across every repo and session of the *spec*. On Orbit it reads the *spec*'s rollup and each ticket's event history and maps events to categories (request-changes and repeated submits to coding standards and automated checks; asks to Spec and decomposition; takeovers and stale leases to tool economy; reopens to automated checks; long or external blockers to information access). On trackers without history it uses comments and session logs. It writes nothing unless asked. Adds the event history operation to the Orbit adapter and a Retro entry to the glossary.

## Acceptance criteria
- [ ] On a scratch *spec* with a planted history, each planted event appears under its mapped category and the list is ranked.
- [ ] On the local tracker the retro completes from comments and session logs.
- [ ] The retro writes nothing to the tracker or repo unless asked.
- [ ] The glossary has a Retro entry.
