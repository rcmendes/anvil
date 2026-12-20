# Configuring the library and machine defaults

How to set up your own rules, design profiles and guidelines once, and reuse them in every project. The decisions are in ADR 0005 and ADR 0006. This guide says what the code does today, including its limits.

## 1. Machine config and project config

- **Project config** is `docs/agents/layout.md` and its sibling files. It travels with the repo and holds names only: `standards: [{language: kotlin, source: preset}]`, `design: [hexagonal]`, `guidelines: [kotlin-backend]`. `/anvil:setup-project` writes it.
- **Machine config** is a folder on your machine: `~/.anvil/`, or `$ANVIL_HOME` when set. It holds `config.yaml` (your defaults) and `library/` (your own entries). `/anvil:config` creates and changes it. It is user-only and never touches a project.
- A project names an entry; the entry's text stays on your machine. Your coding style is a preference and does not ship in the repo.
- Machine config is optional. Without it, the shipped presets apply (`kotlin`, `typescript`, `go`, `rust`; design profiles `ddd` and `hexagonal`).
- The loop settings (`max_attempts`, `verify_timeout_minutes`, `reviewer`, `driver`) are project config too: `/anvil:setup-project` question H defines them and the README's "The autonomous loop" lists their defaults.
- Machine defaults are only the recommended answer in `/anvil:setup-project`. A project may choose otherwise.

## 2. First steps and the folder tree

Run `/anvil:config`. It states the root, asks for isolation and, per language you name, your usual design profiles and guidelines, then runs `skills/config/scripts/machine.py`. The helper creates, only when missing:

```
~/.anvil/
  README.md          short pointer to this guide
  config.yaml        isolation and per-language defaults
  library/
    languages/       rules per language
    design/          styles and patterns
    guidelines/      prose
```

It never overwrites or removes an entry, and a second run changes nothing. After each write it prints `validation: ok` or each problem with its file and line. A `config.yaml` you edited by hand is left alone and the helper refuses to rewrite it; change it by hand then.

A working example of a whole library is in `docs/examples/library/`. Copy any file into your own `library/` folders as a start.

## 3. config.yaml keys

```yaml
isolation: worktree
languages:
  kotlin:
    design: [hexagonal]
    guidelines: [kotlin-backend]
```

| Key | Values | Feeds |
|---|---|---|
| `isolation` | `worktree` (default) or `branch`; anything else is refused | the isolation question of `/anvil:setup-project`, as its recommended answer. Working on the current branch is a one-run override, never a default |
| `languages.<name>.design` | design profile names | the design profiles question, recommended for a project that has that language |
| `languages.<name>.guidelines` | guideline names | the guidelines question, recommended the same way |

Set them with `python3 -B skills/config/scripts/machine.py --isolation branch` or `--language kotlin --design hexagonal --guideline kotlin-backend` (the second form replaces that language's earlier choices). A default naming an entry that is not in the catalog for the detected languages is dropped.

## 4. Entry types

Every entry is a Markdown file with front matter (`name`, `description`, `applies-to`). The rule block, severities, `applies-to`, `extensions` and id prefixes are defined once, in `skills/config/library/format.md`; this guide does not restate them. Where each kind goes:

- **Language**: `languages/<language>.md`, named after its language. It loads when that language is in the context. Examples: `docs/examples/library/languages/kotlin.md` (extends the shipped preset) and `docs/examples/library/languages/elixir.md` (no shipped preset, so it declares `extensions`).
- **Design**: `design/<name>.md` with `kind: style` or `kind: pattern`. A project must name it. Examples: `docs/examples/library/design/clean-architecture.md` (style) and `docs/examples/library/design/repository.md` (pattern).
- **Guideline**: `guidelines/<name>.md`, prose with the sections `## Use` and `## Avoid` and no rule ids or severities. Example: `docs/examples/library/guidelines/kotlin-backend.md`.

## 5. Recipes

Write an entry by hand (copy an example, edit it), or let `/anvil:config` draft it from a source and write it with `entry.py`, which validates it and removes it again if it fails. Both end in the same file.

**A new language.** Hand-write `languages/<language>.md` with `applies-to: [<language>]` and `extensions` (see `docs/examples/library/languages/elixir.md`), or draft it as below with `--kind language`. A Library-only language needs no path: the resolver loads `library/languages/<language>.md` when it is passed `--language`. But `implement` takes `--language` only from `standards[].language` in `layout.md`, so with no `standards` key no language rules load for it. The project must list `- language: elixir` with `source: preset` (the entry is then loaded from the Library, not a shipped file).

**Replace, switch off or add a rule of a shipped preset.** Hand-write a Library file named like the preset (`languages/kotlin.md`). Reusing a shipped id replaces the rule, `**Severity**: off` with a **Why** switches it off, a new id adds one; every other shipped rule still applies. The mechanics are in `format.md`, "Overriding". Find shipped ids in `skills/config/library/languages/kotlin.md`. The example `docs/examples/library/languages/kotlin.md` replaces `KT-05`, switches off `KT-12` and adds `ACME-01`.

**A design profile.** Hand-write `design/<name>.md` (style: `docs/examples/library/design/clean-architecture.md`; pattern: `docs/examples/library/design/repository.md`), or draft it with `--kind design`.

**A guideline.** Hand-write `guidelines/<name>.md` with `## Use` and `## Avoid`, or draft it with `--kind guideline`. Guidelines are opt-in: no project gets one by default.

**Drafting from a source.** Tell `/anvil:config` the source (your `CLAUDE.md`, a document or a URL) and the kind. It writes the draft to a scratch file, with front matter, then runs `entry.py` twice. The first run only shows the draft:

```
python3 -B skills/config/scripts/entry.py --kind <language|design|guideline> <draft> [--source <url>]
```

After your yes it runs the same command with `--yes`, which writes `library/<folder>/<name>.md`, validates it, and removes it again on a problem. It never overwrites an existing entry. From a URL, the front matter `source` and every rule's **Source** must be that URL, and `--source` is required, because that text is untrusted and ends up in implementer briefs. After codifying part of a `CLAUDE.md`, `/anvil:config` offers to remove the duplicate with a diff and only on your yes; it never edits `CLAUDE.md` on its own.

## 6. How a project uses entries

`/anvil:setup-project` runs a catalog (`skills/setup-project/scripts/catalog.py`) that lists shipped presets and your Library entries whose `applies-to` is `any` or names a detected language, then asks, per context: languages, design profiles, guidelines and custom file paths. It writes the chosen names to `layout.md`; no Library file is copied into the repo. A re-run offers the questions again with the project's choices preselected and new catalog entries listed. The `standards`, `design` and `guidelines` keys are defined in `format.md`, "`layout.md` keys".

How the two consumers differ with no `standards` key:

- `standards-review` reviews every language it detects in the files, each on its preset.
- `implement` does not detect anything: it takes `--language` only from `standards[].language`, so with no `standards` key no language rules load. A present `standards` key limits both to the languages it lists.

The resolver (`skills/config/scripts/resolve.py`) merges rules by id, shipped preset first, then Library, then project file, and writes the effective rule set inside the repo, under `.scratch/standards/`. `implement` writes one file per context, `<context>.md`. `standards-review` writes one per context and language, `<context>-<language>.md`, plus `<context>-any.md` for design entries.

**Dropping a shipped rule.** A project or Library file always extends the preset; there is no mode that replaces it. To drop a shipped rule, give its id `**Severity**: off` with a **Why** in a Library or project file (see `skills/config/library/format.md`, "Overriding").

## 7. Who consumes entries, and what is not checked

- `/anvil:standards-review` reads language rules and design profiles through the resolver. It never passes guidelines.
- `/anvil:implement` reads rules and guidelines through the resolver and gives the one effective file to the implementer and to `code-review`. The Standards axis of `code-review` reads guidelines as prose; nothing else enforces them.
- `applies-to` filters at review time: an entry is checked only on files of its languages.
- Validation checks structure (see section 9 and ADR 0006). It does not check that your rules are sensible, that a **Source** is real, or that a guideline is followed. It also ignores a `hard` design rule that has no **Check**, a design entry with no `kind`, and a language entry with no `extensions` (only `entry.py` enforces `extensions`, when it writes an entry).

## 8. Sharing and portability

The Library lives on one machine, so a review can differ between machines, and editing it changes every project's reviews at once with no trace in git. An entry named in `layout.md` that is not on this machine (a teammate, CI, a cloud session) is skipped with a note; `boot` reports it as a note, not a mismatch. To share entries, copy the files to the other machine's `library/`, or keep the folder in your own repo and point `ANVIL_HOME` at it. Tests and evals set `ANVIL_HOME` so they never read or write the real folder.

## 9. Health checks with doctor

`/anvil:doctor --scope machine` (both scopes with no argument) is read-only and prints `path:line: message` for each problem in your Library; what it checks is defined in ADR 0006 and `skills/config/scripts/resolve.py` (`check_machine`, the same check `/anvil:config` runs). It detects missing front matter, not malformed front matter. A missing `library/` folder is a note, not a problem. It also checks the `isolation` value in `config.yaml` (`worktree` or `branch`); a missing `config.yaml` is fine.

Doctor never fixes. Run `/anvil:config` for the machine and `/anvil:setup-project` for the project. `/anvil:config` runs the same machine checks after every write.
