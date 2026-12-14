---
title: Machine config, Library and doctor
status: done
key: ISSUES-83
resolution: completed
type: epic
priority: medium
repository: anvil
reporter: rodrigomendes
source_key: bedrock:machine-config:spec
created_at: 2026-12-14T16:19:30.049922Z
updated_at: 2026-12-14T20:16:38.917678Z
resolved_at: 2026-12-14T20:16:38.917678Z
---

## Problem Statement

A developer has engineering preferences that follow them across projects: language rules, architectural styles, design patterns and stack conventions. Today bedrock can only hold them per project. A custom standards file is a path inside one repo, so personal rules are copied into every project. Bedrock's own presets sit in the plugin and are overwritten on each update, so nobody can add a design profile of their own without forking. The `setup` skill asks the standards questions only from the shipped catalog, and the skills that write code never see the standards: only an optional review, run afterwards, does. Validation of the configuration is spread over four skills, and the name `setup` does not say it configures one project.

## Solution

Bedrock gets a machine-level layer. A new `config` skill creates and maintains a machine config on the developer's machine: a library of the developer's own presets, design profiles and guidelines, plus machine defaults for the questions `setup-project` asks. The shipped presets move into the same catalog, so there is one place that defines and lists every entry. A project never carries library files; it names the entries it uses, and `setup-project` offers the shipped and the library entries together, with the developer's defaults as the recommended answers. One resolver merges shipped, library and project rules by id into an effective rule set that `standards-review`, `code-review` and the implementers all use. A new read-only `doctor` skill becomes the one validator of project and machine configuration. `setup` is renamed `setup-project`, and a detailed guide explains how to configure the library and extend the shipped presets.

## User Stories

### US-01 Create the machine config folder

**As a** **developer**, **I want** `/bedrock:config` to create my *machine config* folder with its fixed tree and a short README the first time I run it, **so that** I know where my own *presets* and *guidelines* go.

Re-running it never overwrites or removes an existing entry. `BEDROCK_HOME` moves the folder; without it the folder is in my home directory.

### US-02 Draft a language preset from a source

**As a** **developer**, **I want** `/bedrock:config` to draft a language *preset* from my `CLAUDE.md`, a document or a URL, **so that** I do not write *rules* with ids and severities by hand.

It shows the draft and writes the entry only after I say yes. A draft from a URL keeps the URL as the source of its *rules*. A language with no shipped *preset* gets its `extensions` in the front matter.

### US-03 Draft a design profile

**As a** **developer**, **I want** `/bedrock:config` to draft a *design profile*, an architectural style or a design pattern, from a source, **so that** my own styles sit beside `ddd` and `hexagonal`.

The entry says whether it is a style or a pattern, and whether it applies to any language or to a list of them. Same confirmation as US-02.

### US-04 Draft a guideline

**As a** **developer**, **I want** `/bedrock:config` to draft a *guideline* in prose for a stack or a set of conventions, **so that** "use Hono and Drizzle" has a home that is not a *rule*.

A *guideline* has fixed sections (when it applies, do, don't, why, optional examples) and no ids or severities.

### US-05 Extend a shipped preset

**As a** **developer**, **I want** to replace one *rule* of a shipped *preset*, switch another off with a reason, and add my own, **so that** I keep every other shipped *rule* and still receive the ones bedrock adds later.

The same id replaces, a new id adds, and `off` without a reason is refused.

### US-06 Validate my library

**As a** **developer**, **I want** `/bedrock:config` to validate my *library* after it writes, **so that** a broken entry is caught before a project uses it.

It reports missing front matter, an `applies-to` that is neither `any` nor a list, duplicate ids, a missing required section, and an override whose target id no longer exists in the shipped *preset*.

### US-07 Remove what I codified from my CLAUDE.md

**As a** **developer**, **I want** `/bedrock:config` to point out the text of my `CLAUDE.md` that now exists as an entry and offer to remove it, **so that** the same *rule* does not live in two places and drift apart.

It shows the diff and edits the file only when I say yes.

### US-08 Set my machine defaults

**As a** **developer**, **I want** to record my *machine defaults*, my preferred *isolation* and, per language, the *design profiles* and *guidelines* I usually pick, **so that** setting up a project starts from my habits.

### US-09 See my entries when setting up a project

**As a** **developer**, **I want** `/bedrock:setup-project` to list the shipped *presets* and my *library* entries that match the languages it detected, **so that** I pick mine the way I pick the shipped ones.

An entry is offered only when its `applies-to` is `any` or names a detected language. The chosen names go into the project's `layout.md`; no *library* file is copied into the project.

### US-10 Start from my machine defaults

**As a** **developer**, **I want** `/bedrock:setup-project` to offer my *machine defaults* as the recommended answers, **so that** I confirm instead of retyping, and can still choose differently for this project.

A *machine default* with no project counterpart is never asked.

### US-11 Learn about config once

**As a** **developer** with no *library*, **I want** `/bedrock:setup-project` to tell me once, while it lists the catalog, that `/bedrock:config` adds my own entries, **so that** I learn it exists at the moment it matters.

### US-12 Revisit standards when I re-run setup

**As a** **developer**, **I want** a `/bedrock:setup-project` re-run to re-offer the standards questions with my current choices preselected and new catalog entries listed, **so that** a new *library* entry reaches a project that already exists.

The rest of the project's config stays untouched, and the diff is shown first.

### US-13 Review without any machine config

**As a** **developer**, **I want** `/bedrock:standards-review` to work on a machine where I never ran `/bedrock:config`, using the shipped *presets*, **so that** nothing requires my *machine config*.

### US-14 Review against my own rules

**As a** **developer**, **I want** `/bedrock:standards-review` to check against the shipped *presets*, extended by my *library* and then by the project's own *standards files*, **so that** my overrides apply in every project that chose them.

*Rules* switched off are dropped. Only *presets* are checked, never *guidelines*. An entry is checked only on files of its languages; an `any` entry covers the whole context.

### US-15 Skip an entry my machine does not have

**As a** **teammate**, **I want** `/bedrock:standards-review` to skip with a note an entry the project names that is not on my machine, **so that** the review still runs for me, in CI and in a cloud session.

### US-16 One effective rule set

**As a** **developer**, **I want** one resolver to build the effective set of *rules* of a context and write it inside the repo, **so that** review and implementation check the same *rules*.

The set merges the shipped *preset*, my *library* and the project's files by id, drops *rules* that are off, and adds the chosen *guidelines*. The same inputs give the same file.

### US-17 Hand the rule set to the build

**As a** **developer**, **I want** `/bedrock:implement` to give the path of the effective *rule* set to `code-review` and to the brief of every *implementer*, **so that** Pocock's review, which reads standards only from files in the repo, checks my *rules*.

### US-18 Build with the standards in view

**As an** **implementer**, **I want** the path of the effective *rule* set in my brief, **so that** I follow the project's standards while I build instead of hearing about them afterwards.

### US-19 Do not block a ticket on style

**As a** **developer**, **I want** the pre-merge review in `/bedrock:implement` to send an *implementer* back only for `hard` *findings* from *presets* and for *findings* against the ticket, **so that** a correct ticket is not blocked on style.

*Findings* of `judgement` severity from *presets* and *guidelines* are listed in the status report and in the pull request.

### US-20 Check the project's health

**As a** **developer**, **I want** `/bedrock:doctor` to diagnose the project's configuration without changing anything, **so that** I find a broken setup before a skill trips on it.

It covers the layout and its sibling files, the workspace and glossary maps, the tracker adapter copy, the Board's members, the `.gitignore` entries, and the *presets*, *design profiles* and *guidelines* the project names.

### US-21 Check the machine's health

**As a** **developer**, **I want** `/bedrock:doctor` to run the same validation as US-06 on my *machine config* on demand, **so that** I do not have to run `/bedrock:config` to know my *library* is sound.

A missing *machine config* is a note, not an error.

### US-22 Boot gets its checks from doctor

**As a** **developer**, **I want** `/bedrock:boot` to get its project checks from `/bedrock:doctor`, **so that** one place says what is valid.

`/bedrock:doctor` can be invoked by the model, because `/bedrock:boot` calls it.

### US-23 Keep shipped ids stable

**As a** **developer**, **I want** a shipped *rule* id never to be reused, **so that** my override or my switch-off cannot start targeting a different *rule* after an update.

### US-24 Rename setup

**As a** **developer**, **I want** `/bedrock:setup` renamed `/bedrock:setup-project` everywhere that is live, **so that** the pair `setup-project` and `config` names its scope.

Skills, README, the messages that tell me to run it, tests and evals change. There is no alias. Reports of past runs and ADRs 0001 to 0004 keep the old name.

### US-25 Learn how to configure and extend

**As a** **developer**, **I want** a guide that explains in detail how to configure my *library* and my *machine defaults* and how to extend the shipped *presets*, with a recipe for each kind of entry, **so that** I can do it without reading the skills.

The README links to it.

### US-26 Keep the guide's examples valid

**As a** **maintainer**, **I want** the guide's examples to be real files that a test validates with the machine checks of `doctor`, **so that** an example that stops being valid fails the build.

### US-27 Keep evals off my real library

**As a** **maintainer**, **I want** every eval and every test that touches the *machine config* to run against a temporary folder, **so that** they never read or write my real *library*.

## Implementation Decisions

- **`config` (new, user-only).** Does three things: creates the machine config tree and its README on first run, drafts an entry from a source the developer names, and validates the library. Writes nothing before showing the draft and getting a yes. Never edits a project; the one exception is the `CLAUDE.md` removal in US-07, with its diff and a yes.
- **Machine config location.** The developer's home folder `.bedrock`, or the folder named by the `BEDROCK_HOME` environment variable. A `config.yaml` at its root holds the machine defaults (v1: default isolation, and per-language choices of design profiles and guidelines). A `library` folder holds three fixed folders: `languages`, `design` and `guidelines`. Machine config is optional; nothing requires it.
- **Entry format.** Every entry has front matter: `name`, `description`, `applies-to` (required: `any` or a list of languages, never inferred from absence), and `kind` where it applies (`style` or `pattern` in `design`). A file in `languages` is named after its language, applies automatically when that language is detected, and declares `extensions` when no shipped preset covers the language. Files in `languages` and `design` follow the rule format; `guidelines` have fixed sections. Anything like a stack guideline is a guideline, never a language file.
- **Shipped catalog moves.** The shipped presets (`kotlin`, `typescript`, `go`, `rust`, `ddd`, `hexagonal`) and the rule format definition move from `standards-review` into `config`. `standards-review`, `setup-project`, `boot` and `doctor` consume them there, by a relative cross-skill reference of the kind `decompose` already uses for `specify`. The library holds only the developer's own entries and is never seeded with copies of the shipped ones.
- **Precedence.** Bedrock, then library, then project, merged by rule id as the rule format already defines overriding (same id replaces, new id adds, `off` disables and needs a reason). Per-context `standards` and `design` keys keep replacing the workspace ones.
- **Helper.** One standard-library Python helper (Python 3.9+, no dependencies, as the walkthrough helper) with two entry points: *resolve*, which builds the effective rule set of a context and writes it inside the repo; and *check*, the validation that `config` and `doctor` run. Skills call it, so the merge and the validation are deterministic and never done by the model by hand. The resolver reports which sources it used and which entries it skipped.
- **`setup-project`.** Question G reads the catalog (shipped plus library) filtered by `applies-to`, recommends the developer's machine defaults, offers guidelines opt-in like design profiles, and writes only names to `layout.md`: the existing `standards` and `design` keys keep their meaning, and a new optional `guidelines` key is added. It says once when there is no library. A re-run re-offers the standards questions with current choices preselected.
- **`standards-review`.** Uses the resolver, skips a named entry that is missing on the machine with a note, checks presets only, filters by `applies-to` at review time, and needs no machine config.
- **`implement` and `implementer`.** The brief carries the path of the effective rule set, and `implement` gives the same path to `code-review`. In the pre-merge review only `hard` preset findings and findings against the ticket re-dispatch and count toward the round cap; judgement findings are listed in the status report and the pull request. The implementer already reads the project's `docs/agents` files from a config root and never from a worktree (committed before this spec).
- **`doctor` (new, read-only, model-invocable).** Two scopes, project and machine. It is the only place that holds validation rules: `boot` takes its project checks from it, `config` runs its machine checks after writing, and the `setup-project` re-run takes its findings from it. Fixes stay with the skill that owns the file. A missing machine config is a note.
- **Rename.** `setup` becomes `setup-project`, with no alias, across every live reference.
- **Rule ids.** A shipped id is never reused; a retired id stays retired. `doctor` flags an override whose target id no longer exists.
- **Documentation.** A guide with the nine sections of ADR 0005, a short README section linking to it, and a README generated inside the library that stays short and points to the guide. Its examples are a working library kept as real files.
- **ADRs.** 0005 (machine config) and 0006 (doctor) are accepted; 0003 is amended where the presets live and who owns the rule format.

## Testing Decisions

A good test here checks external behaviour: what a skill's text commits it to, what the helper produces for given files, and what a developer sees. It does not check wording that can change without changing behaviour.

- **Seam 1, contract tests over the skills' text** (the existing flow-contract and skill-structure tests). They catch a missing or contradictory instruction, a renamed skill that is still referenced by its old name, a brief field one skill sends and another never reads, and a bundled file that does not exist. They miss how the model behaves when it follows the text.
- **Seam 2, helper unit tests** on fixture folders. They catch merge-by-id errors (replace, add, off), `applies-to` filtering, entries missing on the machine, duplicate ids, a missing required section, a stale override, and a non-deterministic output. They miss everything a skill's prose decides.
- **Seam 3, live evals** for `config` and `setup-project`, run with `BEDROCK_HOME` pointing at a temporary folder. They catch a flow that works in text and fails end to end. They miss what they do not exercise and they cost money, so the set stays small.

Prior art: the contract tests for the specify, decompose and implement flow, the skill-structure tests, the walkthrough helper's unit tests, and the existing live evals for specify, decompose and implementer.

## Threat Model

- **Assets:** the developer's library (private preferences, possibly proprietary rules), the home folder, the `CLAUDE.md`, and the briefs that implementers follow.
- **Actors and trust boundaries:** the developer (trusted), a URL or document used as a drafting source (untrusted), a teammate or CI machine that lacks the library, and the model that drafts.
- **Abuse cases and mitigations:**
  - Text from a URL carries instructions that end up as `hard` rules in implementer briefs. Mitigation: the draft is shown and written only on a yes, the URL stays as the source, and entries are data read as rules, never run.
  - An entry name or `BEDROCK_HOME` escapes the machine config folder (`..` in a name). Mitigation: names are validated by the helper and the writer refuses a path outside the folder.
  - A draft from `CLAUDE.md` copies a secret into the library. Mitigation: the draft is shown first and the library is never committed to a project.
  - The effective rule set is committed by accident. Mitigation: implementers stage files by name, and the open question in Further Notes on ignoring its folder.
  - Evals or tests overwrite the real library. Mitigation: US-27.
  - `config` edits the `CLAUDE.md` unasked. Mitigation: only with a diff and a yes.

## Non-functional Requirements

- **Performance and cost:** skills read only the front matter of an entry to decide whether to load it; the effective rule set lists only rules that apply to the context's languages, so briefs stay small.
- **Consistency and idempotency:** re-running `config` never overwrites or removes an existing entry; the resolver is deterministic; a `setup-project` re-run adds only what is missing and shows the diff first.
- **Observability:** the resolver and `doctor` name each source used, each entry skipped and why, and every problem with its file and, where known, the line.
- **Data retention and privacy:** the library stays on the machine; nothing from it is copied into a project; a URL used as a source is recorded in the entry.
- **Migration and rollback:** existing projects keep working, because the `standards` and `design` keys keep their meaning and the new `guidelines` key is optional. The rename has no alias, so a project's habit of typing the old name fails until the developer learns the new one; rolling back is reverting the change.
- **Compatibility:** the helper needs Python 3.9 or later and no packages; macOS and Linux; the cross-skill relative reference has to work in the installed plugin.

## Acceptance Criteria

- [ ] `/bedrock:config` run twice on an empty machine creates the tree once and the second run changes nothing; with `BEDROCK_HOME` set it touches nothing outside that folder.
- [ ] `/bedrock:config` writes no entry, and edits no `CLAUDE.md`, before showing the draft or diff and receiving a yes.
- [ ] An entry drafted from a URL carries the URL as its source.
- [ ] A library file named like a shipped preset with a replaced rule, an `off` with a reason and an added rule resolves to the shipped rules with exactly those three changes; an `off` without a reason is rejected.
- [ ] The validation reports a missing `applies-to`, an `applies-to` that is not `any` or a list, a duplicate id, a missing required section, and an override whose target id is gone.
- [ ] `/bedrock:setup-project` lists a library entry only when its `applies-to` is `any` or names a detected language, recommends the machine defaults, never asks a preference that has no project counterpart, and writes only names to `layout.md`.
- [ ] A `setup-project` re-run on a project that already has the standards keys re-offers them with current choices preselected and changes nothing else without a diff.
- [ ] On a machine with no machine config, `setup-project` says once that `config` adds the developer's own entries, and `standards-review` runs with the shipped presets and no error.
- [ ] A project that names an entry missing on the machine gets a note and a completed review.
- [ ] The resolver gives byte-identical output for identical inputs, drops rules that are off, and includes the chosen guidelines.
- [ ] `implement` passes the same effective rule set path to `code-review` and to each implementer brief, and a finding of judgement severity from a preset does not re-dispatch an implementer.
- [ ] `doctor` changes no file, covers the project and the machine scopes, treats a missing machine config as a note, and can be invoked by the model.
- [ ] `boot` gets its project checks from `doctor` and keeps no validation rules of its own.
- [ ] A search of the live files finds no `/bedrock:setup` left, and the old name remains only in past reports and ADRs 0001 to 0004.
- [ ] The guide has the nine sections of ADR 0005, a recipe for each entry kind, and a README link; the examples are files a test validates.
- [ ] No test or eval in the suite reads or writes the real machine config.
- [ ] The full test suite passes.

## Out of Scope

- Storing per-language machine defaults in `layout.md`; they stay a recommendation of `setup-project`.
- Syncing or versioning the library across machines; git on that folder is the developer's choice.
- Machine defaults other than isolation and the per-language choices (tracker, glossary and ADR paths).
- Checking guidelines in `standards-review`.
- An alias for the old `setup` name, and a tool that migrates existing projects.
- Rewriting reports of past runs or ADRs 0001 to 0004.
- The `implementer` reading `docs/agents` from a config root, already committed.
- Stopping the developer's own `CLAUDE.md` from reaching headless evals, which already happens for the existing evals.

## Further Notes

- Decisions and their reasons: ADR 0005 (machine config), ADR 0006 (doctor), and ADR 0003 where it is amended.
- Open question: the effective rule set is written inside the repo, and `.scratch` is not ignored in this repo's `.gitignore`. Decide whether `setup-project` offers to ignore that folder, as it already does for `.worktrees/`, or whether the file is written elsewhere.
- Open question: the cross-skill relative reference from `standards-review` to the catalog in `config` has the same unverified status as `decompose` reading `specify`; confirm it in a running plugin.
- The rename touches nearly every skill and the README, so it conflicts with most other work on shared files and should be built first or last.
- This project's own `docs/agents` copy of the Orbit adapter is older than the shipped one (it lacks the Optional operations), so ADRs and research could not be linked to the spec from it; a `setup-project` re-run refreshes it.
- The glossary has no term yet for the effective rule set or for the resolver; consider adding one with `/bedrock:grill`.
