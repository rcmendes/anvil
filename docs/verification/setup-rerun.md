# setup scratch re-run

Run on 2026-12-11 against three scratch fixtures under a temporary setup-rerun directory, matching the failed trial's shape: Kotlin and Go source files, `ports/` and `adapters/` folders, and no git remote. Two re-run fixtures had an existing `docs/agents/layout.md` with only one of the two standards keys; the fresh fixture had no `layout.md` and also had `domain/`, so tracker recommendation and both profile recommendations were exercised.

## Fixture: fresh setup, no `layout.md`

The skill's exploration found a single git repo, an empty `git remote -v`, Kotlin and Go sources, `domain/`, `ports/`, `adapters/`, and no tracker already in use. The trial-affecting prompts were:

- **Issue tracker:** "Recommended: `local` — no git remote was found and no tracker is already in use." Accepted: `local`.
- **Verify:** recommended leaving it unset because no build manifest was found; the mixed Kotlin/Go tree is covered by the documented one-command-per-context limit.
- **Languages:** recommended the shipped Kotlin and Go presets.
- **Design profiles:** "Recommended: `[ddd, hexagonal]` — found `domain/` (evidence for `ddd`) and `ports/` + `adapters/` (evidence for `hexagonal`). Profiles are combinable; `none` is exclusive." Accepted: `[ddd, hexagonal]`.

Resulting `layout.md` draft:

```yaml
---
topology: single
isolation: worktree
glossary: GLOSSARY.md
adr: docs/adr/
standards:
  - language: kotlin
    source: preset
  - language: go
    source: preset
design: [ddd, hexagonal]
---
```

## Fixture: `standards` missing, `design` answered

`layout.md` had `design: []` and no `standards` key. The re-run asked, in order:

1. Verify: recommended leaving it blank because no build manifest or test target was found.
2. Languages: recommended accepting the shipped Kotlin and Go presets from `src/App.kt` and `src/tool.go`.
3. Custom standards paths: recommended none; none were found.
4. Isolation extra: offered to add `.worktrees/` to `.gitignore`.
5. Draft: asked for edits before writing.

Resulting frontmatter diff:

```diff
 adr: docs/adr/
 design: []
+standards:
+  - language: kotlin
+    source: preset
+  - language: go
+    source: preset
 ---
```

The design question was skipped because `design: []` was already an explicit answer.

## Fixture: `design` missing, `standards` answered

`layout.md` had Kotlin and Go preset entries and no `design` key. The re-run asked the same verify question, then:

> Recommended: `[ddd, hexagonal]`, because `domain/`, `ports/`, and `adapters/` exist. Which design profiles should apply: these, `none`, another combination, or custom file paths?

Resulting frontmatter diff:

```diff
   - language: go
     source: preset
+design: [ddd, hexagonal]
 ---
```

The language and custom-standards questions were skipped because `standards` was already present.

## Shared behaviour

- With no git remote and no tracker already discovered, question B led with `local` in the fresh fixture; the re-run fixtures did not reopen tracker selection.
- One context still has one `verify` command; a mixed-language tool that needs separate verification is documented as needing monorepo contexts or one chained command.
- No files were edited in the fixtures; the diffs above are the drafts the updated skill would show before writing.
