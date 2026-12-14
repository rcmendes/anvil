---
name: boot
description: "Load the workspace map at session start: every repo's glossary and ADR folder, and any mismatch between layout.md, workspace.yaml and GLOSSARY-MAP.md. Use before working across repos, or when the user says boot, orient or load the workspace."
---

# Boot

Read the three config files once, report what the workspace looks like, and flag where they disagree. Read-only: it changes no file.

## Steps

1. Read `docs/agents/layout.md` (front matter: `topology`, `glossary`, `adr`, `contexts`). If it is missing, say so and point at `/bedrock:setup-project`; stop.
2. Read `.agents/workspace.yaml` and `GLOSSARY-MAP.md` when they exist. `single` needs neither; `monorepo` needs `GLOSSARY-MAP.md`; `multi-repo` needs both.
3. Build one table from `layout.md`, one row per context (single: one row, the root). Resolve each `path` against the folder holding `docs/agents/`, then check on disk:
   - glossary file: `<path>/<glossary>` exists?
   - ADR folder: `<path>/<adr>` exists?
   - repo path exists (multi-repo: and has `.git`)?
4. Compare the sources and list mismatches:
   - a context in one of `layout.md`, `workspace.yaml`, `GLOSSARY-MAP.md` but not another (by name or path);
   - a glossary or ADR path in `GLOSSARY-MAP.md` that differs from `layout.md`;
   - `topology` that contradicts what is required in step 2;
   - a `standards` or `design` entry (top level or per context) whose file does not exist: a path source, resolved like a context `path`, or a preset or profile name with no file under the bedrock skills directory that holds this `boot` skill (`skills/standards-review/presets/<language>.md`, `skills/standards-review/design/<profile>.md`; these are bedrock's files, not files in the booted project), or a `standards` entry whose language has no shipped preset and no `extensions`. Keys are defined in `skills/standards-review/format.md`, also shipped with bedrock.
5. Read each existing glossary, so its terms are in context for the rest of the session. Do not read ADR bodies; list the titles (file names) only.

## Output

```
Topology: <topology>
| Context | Path | Glossary | ADRs |
| api | ./api | api/GLOSSARY.md (ok) | api/docs/adr/ (3) |

Mismatches:
- <one line each>   (or "none")
```

Mismatches are reported, never fixed: the user decides which source is right, then edits it or reruns `/bedrock:setup-project`. A missing glossary or ADR folder is not a mismatch (Pocock's skills proceed silently); mark it `missing`.
