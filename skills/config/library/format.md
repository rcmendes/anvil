# Standards format

The one definition of what a standards file looks like, how a project points at them in `layout.md`, and how rejected findings are remembered. `standards-review`, `setup-project` and `boot` point here and do not restate it. It lives in the `config` skill's catalog, next to the shipped files. The decisions behind this are in bedrock's ADRs 0003 and 0005.

## Front matter

Every shipped file starts with front matter: `name` (the file name without `.md`), `description`, and a required `applies-to`: `any`, or a list of languages such as `[kotlin]`. A missing `applies-to` never means `any`. A language file in `languages/` adds `extensions` (without the dot); a design file in `design/` adds `kind` (`style` or `pattern`). An optional `retired` key lists retired rule ids (see Id below). Quote `description`: it usually contains a colon.

## Rule

One rule per `###` heading, in this order. A standards file is Markdown: a `# <Name> standards` heading, one or two lines on where the rules come from, then the rules.

```md
### KT-04 Business properties are value classes
**Rule**: A business property (an id, an email, a name) is its own type, not a bare primitive.
**Why**: A bare `String` can be passed where an email was meant, and nothing catches it.
**Severity**: judgement
**Source**: https://kotlinlang.org/docs/inline-classes.html
**Example**: optional; a short snippet or a sentence.
```

- **Id**: a short prefix plus a number, unique across every file loaded for a run. A shipped id is never reused: a rule that is removed is retired, and its id stays retired, so a user's override or `off` cannot start targeting a different rule. Retired ids: none yet; when one exists, list it in the file's front matter under `retired`. Presets use `KT`, `TS`, `GO`, `RS`, design profiles `DDD` and `HEX`. A custom file picks its own prefix, or reuses a preset id to override it (see Overriding).
- **Rule**: one sentence, about the code and not about a tool.
- **Why**: one or two sentences.
- **Severity**: `hard` or `judgement`. `hard` means the breach is unambiguous from the code; everything else is `judgement`. A third value, `off`, is only for overriding (see Overriding).
- **Source**: required in presets (a URL or a named section of the official documentation), optional in custom files.
- **Example**: optional.

A rule that standard tooling already enforces (the compiler, a formatter, a linter's default set) does not belong in a file.

## Design profile

A design profile uses the same rule format and is language-agnostic: its rules say what the design must look like, not how a language spells it. Differences:

- Ids use the profile's prefix (`DDD`, `HEX`).
- A rule may add `**In <language>**:` lines under Example with the language's form. A community pattern, one that is not in the language's official documentation, is labelled as such.
- A rule is `hard` only if it also has a `**Check**:` line naming the dependency or import check that proves it (for example "the domain package imports nothing from an infrastructure package"). Without a check it is `judgement`.

## `layout.md` keys

Three optional keys. Workspace default at the top level, or per context under `contexts`.

```yaml
standards:
  - language: kotlin
    source: preset          # preset | a path relative to the folder holding docs/agents/
  - language: kotlin
    source: docs/standards/kotlin.md
  - language: elixir        # a language with no preset needs a path and its extensions
    source: docs/standards/elixir.md
    extensions: [ex, exs]
design: [ddd, hexagonal]    # profile names, or paths to your own files
guidelines: [kotlin-backend]  # guideline names; names only, never paths
```

- **Languages and extensions**: presets exist for `kotlin` (`.kt`, `.kts`), `typescript` (`.ts`, `.tsx`), `go` (`.go`) and `rust` (`.rs`). A language without a preset must give `extensions`.
- **Sources**: `preset` loads the shipped file. A path loads your own file. Both may be listed for one language. A path entry always extends the preset: its rules combine with the preset's by id (see Overriding). There is no way to drop the whole preset; to drop one shipped rule, set it `off` with a **Why**.
- **`standards` scope**: a present `standards` key limits the reviewed languages to the ones it lists; a language found in the files and absent from it is skipped. With no key, `standards-review` reviews every language it detects in the files under review, each on its preset; `implement` detects nothing and takes `--language` only from `standards[].language`, so it loads no language rules.
- **A path-valued `design` entry** is a file of the project's own rules: `implement` and `standards-review` give it to the resolver's `--standards`, never `--design` (which looks names up in the catalog).
- **`guidelines`**: names of Library or shipped guidelines the project opted into; `setup-project` writes them, and `implement` passes them to the resolver as `--guideline`. `standards-review` never does, because guidelines have no ids or severities. A name not on this machine is skipped with a note. `guidelines: []` or no key: none apply, with no default.
- **No `design` key**: no design profile applies. There is no default. `design: []` means the project chose no design profile, with the same effect as no key, and is how `setup-project` records the answer.
- **Per context**: a context's `standards` or `design` replaces the workspace one entirely; it is not merged. A context without its own key uses the workspace one.

## Overriding

Rules from every loaded file combine by id. A custom rule with the same id as a preset rule replaces it. A custom rule with a new id is added. Severity `off` disables a rule; the entry may omit **Rule**, and must carry a **Why** saying why. `off` is how "never for this rule" is recorded.

Worked example, `docs/standards/kotlin.md`, loaded as a `source` path:

```md
# Kotlin standards (this project)

### KT-04 Business properties are value classes
**Rule**: A business property is its own type, except in the `legacy` package.
**Why**: The legacy package predates the convention and is being retired.
**Severity**: judgement

### KT-09 Prefer expression bodies for single-expression functions
**Why**: The team prefers explicit blocks.
**Severity**: off

### ACME-01 Money is never a Double
**Rule**: Amounts of money use the `Money` type, never `Double` or `Float`.
**Why**: Rounding errors in invoices.
**Severity**: hard
```

Result: `KT-04` is replaced, `KT-09` is switched off, `ACME-01` is added, and every other Kotlin preset rule still applies. The ids here are illustrative; the real ones are in the preset files.

## Remembering a rejection

`docs/agents/standards-decisions.md` holds findings the user rejected and chose to remember. The skill reads it before ranking and skips a finding whose rule id and file match an entry. One entry per rejection:

```md
### KT-04 · src/billing/Invoice.kt
- Date: 2026-12-11
- Reason: Wraps a third-party type; the primitive is deliberate.
```

Remembering is always the user's choice. A rule the user wants off for the whole project is not recorded here but as an `off` override in the custom file.
