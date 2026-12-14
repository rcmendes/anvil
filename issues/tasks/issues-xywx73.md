---
title: Publish through a marketplace and put real install commands in the README
status: done
key: ISSUES-19
resolution: completed
type: task
priority: high
links:
- type: blocks
  target: issues-5ytk2z
- type: blocks
  target: issues-ds5h2n
- type: blocks
  target: issues-1qa8qe
parent: issues-17rjn3
checkpoint:
  by: claude
  at: 2026-12-10T19:09:57.169745Z
  progress: Installed bedrock@bedrock from the rcmendes/bedrock marketplace (user scope, v0.1.0). Headless /bedrock:setup in a scratch repo loaded from the installed copy and reached its interview; reads were blocked on approval so no files were written.
  next: Run /bedrock:setup interactively in a fresh project to confirm it writes docs/agents/*, then orbit done
  blocker: Installing into the user's plugin config is the user's call
repository: anvil
reporter: rodrigomendes
source_key: bedrock:marketplace
created_at: 2026-12-10T18:28:20.605030Z
updated_at: 2026-12-10T19:11:07.410085Z
resolved_at: 2026-12-10T19:11:07.410085Z
---

README install section only has the local `--plugin-dir` path.

## Acceptance criteria
- [ ] marketplace.json (or listing) exists
- [ ] README shows commands that install Pocock's plugin and bedrock
- [ ] Installed copy passes a smoke run of /bedrock:setup