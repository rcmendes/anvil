---
title: 'Work tracking: overlap-aware claims, review evidence and approval after merge'
status: done
key: ISSUES-65
resolution: completed
type: task
priority: medium
labels:
- edge:merge
- kind:agent
links:
- type: blocks
  target: issues-185yp6
- type: blocks
  target: issues-1snzcf
parent: issues-zeppha
repository: anvil
reporter: rodrigomendes
source_key: bedrock:bedrock-over-orbit:05-review-loop
created_at: 2026-12-11T18:41:00.984213Z
updated_at: 2026-12-11T18:53:43.248611Z
resolved_at: 2026-12-11T18:53:43.248611Z
---

Repo: bedrock
Kind: agent
Parent: US-10
Delivers: US-08, US-09
Blocked by: ISSUES-63 (merge), ISSUES-64 (merge)

## What to build
With *work tracking* on Orbit: claims are refused while another held ticket touches the same paths; each implementer submits evidence (*verify command* and exit code, the ticket's own checks, commit, files) before reporting; the merger records request-changes on a failed review, which returns the ticket for re-dispatch, and records approval only after the merge into the *integration branch*, which closes the ticket and unblocks its dependents. Without the review capability, the current merge-then-done flow stays. Adds overlap-aware claim, submit evidence and review verdict to the Orbit work-tracking adapter.

## Acceptance criteria
- [ ] On a scratch Board, two tickets with overlapping touches never hold claims at the same time.
- [ ] Every ticket carries submitted evidence including its checks' results.
- [ ] A ticket is approved only after it is merged into the *integration branch*; request-changes returns it to in_progress and it is re-dispatched.
- [ ] Exceeding the attempts cap moves the ticket to needs_human and it is reported, not re-dispatched.
- [ ] On a Board without review, tickets close with done after merge as before.
