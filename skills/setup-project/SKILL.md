---
name: setup-project
description: "Configure a repo or multi-repo workspace for anvil and Matt Pocock's engineering skills: issue tracker, where GLOSSARY and ADRs live, and how repos relate. Run once before first use."
disable-model-invocation: true
triggers: [user]
---

# Anvil setup-project

When a Claude feature this skill names is missing or unusable in your harness — no Skill tool, no multiple-choice tool, no parallel sub-agents, or a refused action — follow the fallback in [the capability map](../harnesses.md) (ADR 0007).

Writes the per-project configuration the engineering skills read. It keeps Pocock's file names (`docs/agents/issue-tracker.md`, `docs/agents/domain.md`) so his skills keep working, and adds `docs/agents/layout.md` and, for several repos, `.agents/workspace.yaml`.

Adapted from mattpocock/skills (`setup-matt-pocock-skills`), MIT License.

Prompt-driven, not a script: explore, present, confirm, then write. Lead every question with the recommended answer. Skip a question when exploration already settled it.

## 1. Explore (read-only)

- Topology: is the current folder a git repo, a folder holding several repos (child folders with `.git`), or a monorepo (`pnpm-workspace.yaml`, `workspaces` in `package.json`, `packages/*`)?
- `git remote -v`: GitHub, GitLab, or other.
- `CLAUDE.md` / `AGENTS.md`, and any existing `## Agent skills` block.
- Existing `GLOSSARY.md`, `GLOSSARY-MAP.md`, `docs/adr/`, `docs/agents/`, `.agents/`.
- Is Pocock's `triage` skill installed? It decides whether triage labels are asked at all.

## 2. Ask, one section at a time

**A. Topology.** `single`, `monorepo` or `multi-repo`. Recommend what exploration found. For `multi-repo`, list the repos found and confirm each one's name and path.

**B. Issue tracker.** `github`, `gitlab`, `jira`, `linear`, `orbit`, `local`, `other`. Recommend from the remote when it identifies a tracker (GitHub `github`, GitLab `gitlab`); with no remote, or a remote that identifies none, recommend `local` unless exploration already found another tracker in use (for example an Orbit Board). For `other`, ask for a one-paragraph description of how to create, read and link issues. The adapters ship in the `trackers/` folder next to this SKILL.md (`github`, `gitlab`, `jira`, `linear`, `orbit`, `local`, `other`): read the chosen one there. For a tracker with no adapter, say so and treat it as `other`.

**C. Doc locations.** Defaults: glossary `GLOSSARY.md`, ADRs `docs/adr/`, relative to each repo root (multi-repo) or the root (single, monorepo). Let the user change either. In a monorepo ask whether contexts get their own glossary and ADR folder.

**D. Triage labels.** Only if `triage` is installed: keep the five defaults (`needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`) unless the user says otherwise.

**E. Isolation and verify command.** Ask: "worktrees (recommended) or new branches?" Say what each does: `worktree` gives every ticket its own `<repo>/.worktrees/<id>` on `ticket/<id>`, so tickets can run side by side; `branch` makes a new `ticket/<id>` branch in the same checkout, so `/anvil:implement` runs a spec's tickets one at a time per repo. One answer for the whole workspace; recommend the machine default (`isolation` in the machine config, see Machine defaults below), else `worktree`. Then, for each context (the repo for `single`), detect its likely verify command and ask the user to confirm or edit it: `package.json` scripts (`test`, or `check`/`lint`/`build` chained with it, using the lockfile's package manager), `Makefile` (`make test` or `make check`), `build.gradle(.kts)` (`./gradlew test`), `Cargo.toml` (`cargo test`), `go.mod` (`go test ./...`), `pyproject.toml` (`pytest`). Show what was found and why. If nothing is found, ask; an empty answer leaves `verify` out. One context has one `verify` command. A mixed-language tree whose tools need separate verification (a Go tool inside a Kotlin repo) has to be modelled as a monorepo with contexts, or given one chained command; anvil does not keep per-language verify commands inside one context.

**F. Work tracking.** Offer only when B is `orbit`, `orbit` is on PATH, and `orbit capabilities --json` returns `ok` with `lease` among its capabilities. Otherwise skip this section without a word. Ask once: "Record claims, checkpoints and questions in the tracker while tickets are built? (recommended: yes)". On no, write nothing.

**F2. Review policy rules.** Ask only when F was accepted on Orbit, `orbit capabilities --json` returns `ok`, lists `policy`, and lists `submit`, `approve` and `request_changes` under `data.workflow.transitions`, and the Board's `config.toml` does not already hold all five `anvil-*` rules of `trackers/orbit.policy-rules.md`. Otherwise skip it without a word. Ask once: "Add Board rules so the reviewer must differ from the author, approval needs evidence and a recorded gate result, and a `max_attempts` limit escalates to a person? (opt-in, default no)". "record gate" must be able to run for the approve rule to ever pass, so the rule `anvil-approve-gate` is added only when `orbit capabilities --json` lists `properties`; a Board with `properties` but no review `workflow` is skipped by this question as a whole. On yes, the rules use the `max_attempts` value of question H, defined below and asked before the rules are written (see "Board `config.toml` policy rules"). On no, write nothing.

**G. Standards.** What `/anvil:standards-review` checks code against, and what the implementer and `code-review` read. Questions in order; for `multi-repo` and `monorepo` ask them for each context, and say so when answers match.

*The catalog.* After detecting the context's languages (from its file extensions; those with a preset are listed in `../config/library/format.md`), run `python3 -B <catalog> --language <name>...` once per context, where `<catalog>` is `scripts/catalog.py` relative to this installed SKILL.md (`skills/setup-project/scripts/catalog.py` of this plugin), not your cwd. It prints JSON and changes nothing. `entries` lists the shipped presets and the Library entries whose `applies-to` is `any` or names a detected language, and nothing else: never offer an entry it did not list. `defaults` holds the machine defaults for those languages (`isolation`, `design`, `guidelines`). `library: false` means the machine has no Library entry.

*Machine defaults.* A default is only the recommended answer: lead the question with it, say it comes from the machine config, and let the project choose otherwise. A default naming something not in `entries` is already dropped. A preference with no project counterpart (where the Library lives, a language the context does not have) is never asked.

1. **Languages.** List the `languages` entries from `entries` (shipped presets and Library entries for the detected languages, with their descriptions). Recommend the shipped preset for each detected language and accept it by default. A Library entry of the same name extends the preset; say so.
2. **Design profiles.** Ask for a list, not a single choice: `none` (no design rules), or any of the `design` entries (`ddd`, `hexagonal` and the user's own, with their descriptions), and paths to your own files. `none` is exclusive; the other answers can be combined. Recommend the machine default `design` names. With none, recommend `ddd` only on evidence such as a `domain/` folder, `hexagonal` only on evidence such as `ports/` or `adapters/` folders, and both when both kinds of evidence exist; say what was found. Without a default or evidence preselect nothing. `none` is a valid answer.
3. **Guidelines.** Opt-in, like design profiles: list the `guidelines` entries with their descriptions and ask for any of them, or `none`. Recommend the machine default `guidelines` names; otherwise preselect nothing, because a stack guideline is wrong for other code in the same language.
4. **Custom standards paths.** Ask for any file of the project's own rules, per language. A language with no preset needs its extensions too.

When `library` is `false`, say once, while listing the catalog (not per context), that `/anvil:config` adds your own entries; then go on with the shipped ones.

**H. Loop settings.** The implement, review, verify and fix loop of ADR 0009. Ask the four settings together, leading each with its default, and write each to `layout.md`:

- `max_attempts:` the fix rounds allowed per ticket (default 3, a whole number of at least 1). When F2 is accepted, this same value is written to the Board's `max_attempts` rule (see "Board `config.toml` policy rules").
- `verify_timeout_minutes:` the time limit for one verify run (default 30, a positive number of minutes; fractions are allowed).
- `reviewer:` who reviews the diff, called headless with the diff and the review skill. Recommend a stronger model in the current *harness*, written `<harness>:<model>` (`claude:opus` on Claude Code, whose implementer runs `sonnet`); name the model and say it is stronger than the implementer's. For another *harness* (`claude`, `codex` or `devin`) write its name alone, such as `codex`. On a *harness* other than Claude Code ask which model is stronger than the implementer's there.
- `driver:` `native` (Dynamic Workflow and Stop hook, Claude Code only) or `prose` (skill prose calling the gate script). Recommend the current *harness*'s own: `native` on Claude Code, else `prose`.

An absent key uses its default, so an updated project runs without a re-run. Run `python3 -B <loop_settings> <config root> --harness <name>`, where `<loop_settings>` is `scripts/loop_settings.py` next to this SKILL.md: it prints each setting's effective value and `missing`, the keys the layout lacks. A key in `invalid` has a value the loop does not accept and uses the default for; ask it again, like a missing one. Why these defaults: ADR 0009.

## 3. Show a draft, let the user edit, then write

### `docs/agents/layout.md`

The machine-readable source of truth. Front matter only matters; keep the prose to one line.

```md
---
topology: multi-repo        # single | monorepo | multi-repo
isolation: worktree         # worktree | branch (question E)
verify: npm test            # single only: the context's verify command
glossary: GLOSSARY.md       # path inside each repo/context
adr: docs/adr/              # path inside each repo/context
contexts:                   # multi-repo: repos; monorepo: contexts; single: omit
  - name: api
    path: ./api         # relative to the folder holding docs/agents/
    verify: ./gradlew test
  - name: web
    path: ./web
    verify: pnpm test
standards:                  # question G: one entry per accepted language
  - language: kotlin
    source: preset
max_attempts: 3
verify_timeout_minutes: 30
reviewer: claude:opus
driver: native
design: []                  # question G: none; or [ddd, hexagonal]
guidelines: []              # question G: none; or [kotlin-backend]
---
```

`verify` sits at the top level for `single` and on each context otherwise.

`layout.md` may also carry `standards`, `design` and `guidelines` keys, at the top level or per context. They are optional and defined in `../config/library/format.md`, which is their only definition. Write names only: a preset name, a design or guideline name, or a path of the project's own file; copy no Library file into the project. A path-valued `design` entry is read as a standards file given to `--standards` (see `format.md`, `implement` section 4 and `standards-review` step 2), so write a path there only for the project's own rules. On a fresh run question G writes all three explicitly: a `standards` entry (`language`, `source: preset`) for each accepted language, `design: []` and `guidelines: []` when the answer is `none`, so a re-run can tell an answer from an absent key. On a re-run it writes whichever key was missing.

### `docs/agents/domain.md`

Pocock's consumer rules, with the real paths filled in from `layout.md`: what to read before exploring (every glossary and ADR folder that touches the area), and "if a file is missing, proceed silently". Multi-repo: state that each repo has its own glossary and ADRs and the agent reads those of every repo the work touches.

### `docs/agents/issue-tracker.md`

The chosen adapter file from `trackers/`, copied verbatim (every operation, the Optional operations section, any stock-skill sections the adapter has, and the Default names block), preceded by its settings (for example `github_repo`). Never write a shorter summary or invent operations: later skills follow these operations by name.

### `docs/agents/triage-labels.md`

Only when D ran.

### `docs/agents/work-tracking.md`

Only when F was accepted. Copy `trackers/<tracker>.work-tracking.md` (`orbit.work-tracking.md`) verbatim, every operation included; skills follow its operations by name (claim, claim in worktree, heartbeat, checkpoint, ask, answer, finish, takeover), plus its Optional operations (claim without overlap, submit, record gate, review verdict). Its absence means work tracking is off.

### Board members

Only when F was accepted, on a first run and on a rerun. "claim in worktree" needs each repo to be a member of the Board; otherwise a ticket has no Repository and the claim fails with `NOT_A_REPOSITORY`. Compare `orbit repo list --json` with the repos in `layout.md` (the root for `single`). For each one missing, show `orbit repo add <repo path>` and run it only after the user confirms: it changes the Board, not the project repo. Tickets created before it then work too.

### Board `config.toml` policy rules

Only when F2 was accepted. Never part of the project repo: the file is the Board's `config.toml` (`data.discovery.root` of `orbit doctor --json`, plus `/config.toml`). Take the five rules (four without `anvil-approve-gate` when `properties` is not listed) from `trackers/orbit.policy-rules.md` with `<cap>` set to the `max_attempts` value written in `layout.md` (question H), skip any whose name is already in the file, show the lines to append as a diff, and append them only after the user confirms. Run `orbit doctor --json` afterwards; a `CONFIG_ERROR` means the file is invalid, so restore it from the diff and tell the user. Never edit Orbit's issue files.

### Root pointers

- `GLOSSARY-MAP.md` (monorepo or multi-repo): one line per context, with the path to its glossary and ADR folder. Pocock's skills (`domain-modeling` and the others) follow this file to find per-context glossaries and ADR folders, so its paths must match `layout.md` exactly. Tested: they do not reliably follow `domain.md` alone.
- `.agents/workspace.yaml` (multi-repo): repo names, paths, and one line on each repo's role.
- An `## Agent skills` block whose only home is `AGENTS.md`; ask before creating it. When `CLAUDE.md` exists it holds exactly one pointer line to `AGENTS.md`, never a copy of the block. The block points at the files above, nothing more, including `docs/agents/work-tracking.md` when written.

### Isolation extras

- With `worktree`, offer to add `.worktrees/` to each repo's `.gitignore` (creating the file if absent). Show the diff first; skip repos that already ignore it.

### Re-running on an older project

If `layout.md` already exists, ask only what is missing or can be improved, then show the diff and change just those keys, leaving the rest of the file untouched.

A project set up before this change may still hold the `## Agent skills` block in `CLAUDE.md`: move it verbatim into `AGENTS.md` (creating `AGENTS.md` if needed) and replace it in `CLAUDE.md` with the one-line pointer. The move is idempotent — a re-run on the new layout finds `AGENTS.md` already holding the block and `CLAUDE.md` already holding the pointer, and changes nothing.

1. **Diagnose with `doctor`.** Do not compare anything yourself (ADR 0006): run `anvil:doctor --scope project --root <config root>`, where `<config root>` is the folder holding `docs/agents/`, and read its findings. It names stale `issue-tracker.md` and `work-tracking.md` copies by section, repos missing from the Orbit Board, a missing `.worktrees/` entry in `.gitignore`, and sources, presets or profiles that cannot be found. It writes nothing; the fixes below are yours.
2. **Missing keys.** Ask `isolation`, the keys of `loop_settings.py`'s `missing` and `invalid` (question H, only those), `verify` per context, and each part of question G independently when its key is absent: the standards questions when `standards` is absent, the design question when `design` is absent, the guidelines question when `guidelines` is absent.
3. **Standards questions again.** For the keys already present, re-offer the questions of G with the project's current choices preselected (they take precedence over the machine defaults, which only fill an empty answer) and the catalog's entries that the layout does not name yet listed as new, so the user can add them. A present `standards` key limits the languages reviewed, so a language detected now and absent from it is offered as a new entry rather than added silently. Change a key only when the answer differs from the current value; leave every other key and file untouched. Before writing, show the diff: the re-run shows a diff of the `standards`, `design` and `guidelines` key changes before writing them.
4. **Fix what `doctor` found**, each fix after its diff and the user's yes: for stale adapter copies, replace the operations, the Optional operations section, the sections the stock skills look up by heading and the Default names block with the adapter's (adding missing ones), keeping the project's own settings (`github_repo`, `jira_project`, ...) and any edits the user marks as intentional; `orbit repo add` for a missing Board member (see Board members); the `.worktrees/` line in `.gitignore` (see Isolation extras). A tracker with no adapter is left alone, as `doctor` does.

Never overwrite an existing file without showing the diff first.
