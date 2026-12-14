---
title: 'Rewrite specify: single-file spec, rich stories, glossary check, size check'
status: done
key: ISSUES-41
resolution: completed
type: task
priority: medium
parent: issues-46c0vz
repository: anvil
reporter: rodrigomendes
created_at: 2026-12-11T12:51:21.825576Z
updated_at: 2026-12-11T12:54:25.699050Z
resolved_at: 2026-12-11T12:54:25.699050Z
---

Rewrite skills/specify/SKILL.md for the single-file design settled in ISSUES-40.

- Stories are headings `### US-NN <title>` inside the spec, with a `Repo: <name>` line in multi-repo workspaces only, and no status.
- Actors in bold, glossary terms in italic, every occurrence inside a story.
- Put the marking rule and the glossary check in one reference file in skills/specify/ (first verify another skill can read it).
- Self-check: undefined marked terms and alias or misuse flags, advisory, quoted sentence, never blocking, never editing the glossary.
- Check the body length against the tracker limit: warn near it, stop over it, never truncate.
- Keep the three NEW sections and the multi-repo rules; keep the Adapted from line.

## Acceptance criteria
- [ ] specify writes one spec with inline stories and no stories/ folder or child story issues
- [ ] A scratch spec with a planted unknown term and a planted alias reports both without blocking publication
- [ ] An over-limit spec stops with a message and publishes nothing
- [ ] The reference file exists and is read by specify