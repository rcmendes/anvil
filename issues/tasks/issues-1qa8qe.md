---
title: Decide what to do with the untracked Orbit files in the repo root
status: done
key: ISSUES-18
resolution: completed
type: task
priority: medium
parent: issues-17rjn3
repository: anvil
reporter: rodrigomendes
source_key: bedrock:orbit-files
created_at: 2026-12-10T18:28:20.471564Z
updated_at: 2026-12-10T18:43:02.889006Z
resolved_at: 2026-12-10T18:43:02.889006Z
---

`.mcp.json`, `AGENTS.md`, `CLAUDE.md`, `.codex/`, `.cursor/`, `.devin/`, `.agents/`, `opencode.json`. A `.mcp.json` at a plugin root would ship an Orbit MCP server to every installer.

## Acceptance criteria
- [ ] Each is committed, gitignored or deleted
- [ ] Nothing that changes an installer's MCP servers ships by accident