---
name: boot
description: "Load the workspace map at session start: every repo's glossary and ADR folder, and any mismatch between layout.md, workspace.yaml and GLOSSARY-MAP.md (found by doctor). Use before working across repos, or when the user says boot, orient or load the workspace."
---

# Boot

When a Claude feature this skill names is missing or unusable in your harness — no Skill tool, no multiple-choice tool, no parallel sub-agents, or a refused action — follow the fallback in [the capability map](../harnesses.md) (ADR 0007).

Read `layout.md` once, report what the workspace looks like, and list the mismatches `/anvil:doctor` finds. Read-only: it changes no file.

## Steps

1. Read `docs/agents/layout.md` (front matter: `topology`, `glossary`, `adr`, `contexts`). If it is missing, say so and point at `/anvil:setup-project`; stop.
2. Build one table from `layout.md`, one row per context (single: one row, the root). Resolve each `path` against the folder holding `docs/agents/`, then check on disk whether `<path>/<glossary>` and `<path>/<adr>` exist. This is display only; a missing one is marked `missing`, never a mismatch.
3. Run `/anvil:doctor` with `--scope project` (Skill tool, skill `anvil:doctor`) against that folder (it passes the folder holding `docs/agents/` as `--root`; `--scope project` leaves the machine config out), and take its problems as the mismatches, each with its file. Its `note:` lines are notes, not mismatches (for example a preset or guideline that is not on this machine). Boot checks nothing else: what is valid, and what disagrees with what, is doctor's to say (ADR 0006).
4. Read each existing glossary, so its terms are in context for the rest of the session. Do not read ADR bodies; list the titles (file names) only.

## Output

```
Topology: <topology>
| Context | Path | Glossary | ADRs |
| api | ./api | api/GLOSSARY.md (ok) | api/docs/adr/ (3) |

Mismatches:
- <one line each>   (or "none")
```

Mismatches are reported, never fixed: the user decides which source is right, then edits it or reruns `/anvil:setup-project`. A missing glossary or ADR folder is not a mismatch (Pocock's skills proceed silently); mark it `missing`. Notes from doctor are listed after the mismatches under `Notes:`.
