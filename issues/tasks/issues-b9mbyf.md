---
title: 'Add bedrock:boot: load every repo''s glossary and ADR map at session start'
status: done
key: ISSUES-6
resolution: completed
type: task
priority: high
parent: issues-n97jj5
repository: anvil
reporter: rodrigomendes
source_key: bedrock:boot
created_at: 2026-12-10T18:28:18.622305Z
updated_at: 2026-12-10T18:33:44.597749Z
resolved_at: 2026-12-10T18:33:44.597749Z
---

Reads `.agents/workspace.yaml` and `GLOSSARY-MAP.md` once so the agent knows every repo's glossary and ADR folder before working across repos.

## Acceptance criteria
- [ ] Skill reads layout.md, workspace.yaml and GLOSSARY-MAP.md and reports mismatches between them
- [ ] Works for single, monorepo and multi-repo topologies
- [ ] Live-tested on a two-repo scratch workspace