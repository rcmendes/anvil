# Configuring the library and machine defaults

How to set up your own rules, design profiles and guidelines once, and reuse them in every project. The decisions are in ADR 0005 and ADR 0006. This guide says what the code does today, including its limits.

## 1. Machine config and project config

- **Project config** is `docs/agents/layout.md` and its sibling files. It travels with the repo and holds names only: `standards: [{language: kotlin, source: preset}]`, `design: [hexagonal]`, `guidelines: [kotlin-backend]`. `/bedrock:setup-project` writes it.
- **Machine config** is a folder on your machine: `~/.bedrock/`, or `$BEDROCK_HOME` when set. It holds `config.yaml` (your defaults) and `library/` (your own entries). `/bedrock:config` creates and changes it. It is user-only and never touches a project.
- A project names an entry; the entry's text stays on your machine. Your coding style is a preference and does not ship in the repo.
- Machine config is optional. Without it, the shipped presets apply (`kotlin`, `typescript`, `go`, `rust`; design profiles `ddd` and `hexagonal`).
- Machine defaults are only the recommended answer in `/bedrock:setup-project`. A project may choose otherwise.

## 2. First steps and the folder tree

Run `/bedrock:config`. It states the root, asks for isolation and, per language you name, your usual design profiles and guidelines, then runs `skills/config/scripts/machine.py`. The helper creates, only when missing:

```
~/.bedrock/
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
| `isolation` | `worktree` (default) or `branch`; anything else is refused | the isolation question of `/bedrock:setup-project`, as its recommended answer. Working on the current branch is a one-run override, never a default |
| `languages.<name>.design` | design profile names | the design profiles question, recommended for a project that has that language |
| `languages.<name>.guidelines` | guideline names | the guidelines question, recommended the same way |

Set them with `python3 -B skills/config/scripts/machine.py --isolation branch` or `--language kotlin --design hexagonal --guideline kotlin-backend` (the second form replaces that language's earlier choices). A default naming an entry that is not in the catalog for the detected languages is dropped.

## 4. Entry types

Every entry is a Markdown file with front matter. `applies-to` is required: `any` or a list of languages such as `[kotlin]`. A missing key never means `any`. Quote `description`, because it usually contains a colon. The full rule format is in `skills/config/library/format.md`.

**Language** (`languages/<language>.md`). The file name is the language. It applies automatically when that language is detected in the files under review. Front matter: `name`, `description`, `applies-to`; a language with no shipped preset also needs `extensions` (without the dot). Body: a `# <Name> standards` heading, then one rule per `###` heading:

```md
### KT-05 Title
**Rule**: one sentence about the code.
**Why**: one or two sentences.
**Severity**: hard | judgement | off
**Source**: optional in your own files (required in shipped presets)
```

`hard` means the breach is unambiguous from the code; everything else is `judgement`. `off` is only for overriding and needs a **Why**. Example: `docs/examples/library/languages/kotlin.md` and `docs/examples/library/languages/elixir.md`.

**Design** (`design/<name>.md`). Same rule format, plus `kind: style` or `kind: pattern` in the front matter. A rule is `hard` only if it carries a `**Check**:` line naming the import or dependency check that proves it. Examples: `docs/examples/library/design/clean-architecture.md` (style) and `docs/examples/library/design/repository.md` (pattern). A design entry applies only when a project names it.

**Guideline** (`guidelines/<name>.md`). Prose with the fixed sections `## Use` and `## Avoid`, and no rule ids or severities. Example: `docs/examples/library/guidelines/kotlin-backend.md`.

Rule ids are a short prefix plus a number, unique across every file loaded. A Library file with the same name as a shipped preset extends it by id. The shipped prefixes are `KT`, `TS`, `GO`, `RS`, `DDD`, `HEX`; pick your own for new rules.

## 5. Recipes

**A new language.** Create `languages/<language>.md` with `applies-to: [<language>]` and `extensions`. See `docs/examples/library/languages/elixir.md`. A language with no preset also needs a project to list it under `standards` with a path, or to have the language detected from `extensions`.

**Replace a rule of a shipped preset.** Create a file named like the preset (`languages/kotlin.md`) and give a rule the same id as the shipped one. Yours replaces it; every other shipped rule still applies, so rules bedrock adds later still arrive. Find ids in the shipped file, `skills/config/library/languages/kotlin.md`. See `KT-05` in `docs/examples/library/languages/kotlin.md`.

**Switch a rule off.** In the same file, add the shipped id with `**Severity**: off` and a **Why**. See `KT-12` in `docs/examples/library/languages/kotlin.md`. An `off` for an id the shipped preset does not have is a validation problem.

**Add a rule.** A new id in the same file adds it (`ACME-01` in the same example).

**A design profile.** A style (how the whole codebase is shaped): `kind: style`, `applies-to: any` (`docs/examples/library/design/clean-architecture.md`). A pattern (one recurring solution): `kind: pattern`, usually `applies-to` a list of languages (`docs/examples/library/design/repository.md`).

**A guideline.** `guidelines/<name>.md` with `## Use` and `## Avoid`. Guidelines are opt-in: no project gets one by default, because a stack guideline is wrong for other code in the same language.

**Drafting from a source.** Tell `/bedrock:config` the source: your `CLAUDE.md`, a document or a URL, and the kind. It writes a draft, shows it, and writes the entry only after your yes (`skills/config/scripts/entry.py`, with `--yes`). It validates the written entry and removes it again when it fails, and never overwrites an existing entry. A URL becomes the entry's `source` and every rule's **Source**, because that text is untrusted and ends up in implementer briefs. After codifying part of a `CLAUDE.md`, it offers to remove the duplicate with a diff and only on your yes; it never edits `CLAUDE.md` on its own.

## 6. How a project uses entries

`/bedrock:setup-project` runs a catalog (`skills/setup-project/scripts/catalog.py`) that lists shipped presets and your Library entries whose `applies-to` is `any` or names a detected language, then asks, per context: languages, design profiles, guidelines and custom file paths. It writes the chosen names to `layout.md`; no Library file is copied into the repo. A re-run offers the questions again with the project's choices preselected and new catalog entries listed.

Rules of the keys, as the code behaves today:

- A present `standards` key limits the reviewed languages to the ones it lists. No key means every language detected in the files, each on its preset.
- A path-valued `design` entry is a file of the project's own rules; it goes to the resolver's `--standards`, never `--design`.
- `guidelines` are names only. `implement` passes them to the resolver; `standards-review` never does.
- A context's `standards` or `design` replaces the workspace one entirely.

The resolver (`skills/config/scripts/resolve.py`) merges rules by id in this order: shipped preset, Library, project file. A same id replaces, a new id adds, `off` drops the rule. It writes the effective rule set to `.scratch/standards/<context>.md` inside the repo.

**Known limit: `mode: replace`.** `format.md` describes `mode: replace` on a project `standards` entry (drop the preset for that language). The resolver does not implement it: a project that sets `mode: replace` still gets extend behaviour, and the preset's rules stay. To drop a preset rule, use an `off` override.

## 7. Who consumes entries, and what is not checked

- `/bedrock:standards-review` reads language rules and design profiles, through the resolver. It never reads guidelines, which have no ids or severities.
- `/bedrock:implement` reads rules and guidelines, through the resolver, and gives the one effective file to the implementer and to `code-review`. Guidelines are enforced by the Standards axis of `code-review`, which reads prose.
- In `implement`'s pre-merge review, only `hard` preset findings and Spec findings trigger a re-dispatch. Judgement findings are reported.
- `applies-to` filters at review time: an entry is checked only on files of its languages; `any` covers the whole context.

Not checked: whether your rules are sensible, whether a rule's **Source** is real, whether a `hard` design rule's **Check** is accurate, or that a guideline is followed by anything other than a reader. Validation looks at structure only: front matter, `applies-to`, required fields, duplicate ids and `off` overrides of unknown ids.

## 8. Sharing and portability

The Library lives on one machine, so a review can differ between machines, and editing it changes every project's reviews at once with no trace in git. An entry named in `layout.md` that is not on this machine (a teammate, CI, a cloud session) is skipped with a note; `boot` reports it as a note, not a mismatch. To share entries, copy the files to the other machine's `library/`, or keep the folder in your own repo and point `BEDROCK_HOME` at it. Tests and evals set `BEDROCK_HOME` so they never read or write the real folder.

## 9. Health checks with doctor

`/bedrock:doctor --scope machine` (or both scopes with no argument) runs `skills/config/scripts/resolve.py --check` through its helper. It is read-only and reports `path:line: message` for each problem: missing or malformed front matter, an `applies-to` that is neither `any` nor a list, a missing `**Rule**`, `**Why**` or `**Severity**`, a duplicate rule id, a missing `## Use` or `## Avoid`, an entry name that escapes its folder, and an `off` override whose id the shipped preset does not have. A missing machine config is a note. Doctor never fixes: run `/bedrock:config` for the machine and `/bedrock:setup-project` for the project. `/bedrock:config` runs the same machine checks after every write.
