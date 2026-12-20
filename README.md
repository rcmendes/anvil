<div align="center">

# ⚒️ Anvil

### The setup layer that turns Matt Pocock's engineering skills into a multi-repo workflow.

**One plugin. Fourteen skills. Seven trackers. Zero CLIs.**

[![Version](https://img.shields.io/badge/version-0.4.0-blue)](./.claude-plugin/plugin.json)
[![License](https://img.shields.io/badge/license-MIT-green)](./LICENSE)
[![Status](https://img.shields.io/badge/status-alpha-8a2be2)](https://github.com/rcmendes/anvil)

</div>

Anvil is a plugin that ships [Matt Pocock's engineering skills](https://github.com/mattpocock/skills) alongside its own, and does the setup work they assume away: it wires your issue tracker, your repos, your glossaries and ADR folders, your coding standards, and your verification command into one project configuration — then every skill reads from it. Specs hold their user stories inline, tickets carry typed blocking edges, and one spec can span several repositories with one integration branch and one draft PR per repo.

Skills it doesn't change (`tdd`, `grilling`, `domain-modeling`, `prototype`, `research`, ...) are his, vendored into Anvil (a few, such as `code-review` and `triage`, carry small Anvil edits), so installing Anvil is all you need. There is no CLI of its own — the tracker is the source of truth for specs and tickets, and `docs/agents/` is the source of truth for how skills read them.

**14 skills · 7 trackers · 0 CLIs · 100% Markdown config**

## Install

Anvil is a plugin in each harness; installing it is all you need. Run `setup-project` once per project afterwards (see Quickstart).

### Claude Code

```
/plugin marketplace add rcmendes/anvil
/plugin install anvil@anvil
```

To try a local checkout instead: `claude --plugin-dir /path/to/anvil`.

**Sandbox and approvals.** Skills run git writes, scripts and network calls (trackers, `gh`/`glab`/`orbit`, plugin updates), and a refused action ends the step as a blocker rather than a workaround. Let Claude Code's permission mode approve them: answer the prompts, or run headless with `--permission-mode acceptEdits` plus `--allowedTools` for the commands the skills need — `--dangerously-skip-permissions` only inside a disposable environment.

### Codex

```
codex plugin marketplace add rcmendes/anvil
codex plugin add anvil@anvil
```

To try a local checkout instead: `codex plugin marketplace add /path/to/anvil`, then `codex plugin add anvil@anvil`.

**Sandbox and approvals.** Run with `--sandbox workspace-write --ask-for-approval on-request` (Codex's Auto preset): edits, git commits and local commands inside the workspace run on their own, while network calls and writes outside it pause for approval. `--ask-for-approval never` skips the pauses but keeps the workspace sandbox, so anything outside it is refused — widen to `danger-full-access` only inside a disposable environment. A refused action ends the step as a blocker.

### Devin

```
devin plugins install rcmendes/anvil
```

To try a local checkout instead: `devin plugins install --local /path/to/anvil` (linked to the folder, this machine only).

**Sandbox and approvals.** Devin's default permission mode refuses script runs, which several Anvil skills need (`doctor`, `setup-project`, `pr`, `standards-review`, `walkthrough` and `implement`'s standards resolver). Run with smart permission mode — `devin --permission-mode smart`, the mode the evals use; scripted runs add `--respect-workspace-trust=false` — so judged-safe commands run. Trust the workspace when Devin asks. A refused action ends the step as a blocker.

Some skills are degraded in Codex and Devin — they run documented fallbacks instead of native features. [`skills/harnesses.md`](skills/harnesses.md#degraded-skills-per-harness) lists which.

## Quickstart

```
/anvil:setup-project     # once per project: topology, tracker, docs, standards, verify
/anvil:specify           # turn the conversation into one spec with inline user stories
/anvil:decompose         # break the spec into one-repo tickets with typed blocking edges
/anvil:implement         # build the tickets test-first, one isolated worktree each
/anvil:pr                # open one draft PR per repo, in merge order, siblings linked
/anvil:retro             # rank what to improve in the agent's environment
```

`setup-project` asks the topology (single, monorepo, multi-repo), the issue tracker, where glossaries and ADRs live, which languages and design profiles apply, and confirms a per-repo `verify` command. It writes the configuration every other skill reads.

## Why Anvil

Pocock's skills assume a single repo, one tracker, and conventions fixed in the skill text. Real projects differ:

| The usual problem | Anvil's answer |
| --- | --- |
| Skills hardcode one issue tracker | Seven adapters — GitHub, GitLab, Jira, Linear, Orbit, local files, `other` — behind one operation set, so skills never name a tracker |
| Work spans repositories but the spec does not | One spec, tickets per repo, typed `merge`/`snapshot`/`release` blocking edges, one integration branch per repo |
| Every project documents differently | `docs/agents/` and `GLOSSARY-MAP.md` point skills at your glossary and ADR locations instead of fixed paths |
| Stories become files or issues you have to sync | Stories are inline `### US-NN` headings in the spec; only tickets exist as tracker issues |
| Agents build without your standards | Per-language standards presets and design profiles (`ddd`, `hexagonal`) reviewed against every change |
| "It worked in the demo" | An explicit verification status, in the README and [docs/STATUS.md](./docs/STATUS.md), saying what ran and what was only re-read |

Anvil is deliberately narrow. It is not a project-management suite, a CI system, or a framework. It is the smallest setup layer that lets Pocock's skills work the way your project actually looks.

### Built for

- **Solo builders** who want spec → tickets → implementation → PRs without leaving the conversation.
- **Multi-repository products** where one feature touches the API, the web app, and the infrastructure.
- **Teams with standards** who want agents checked against the same rules as humans, opt-in and never auto-edited.

## Skills

| Skill | What it does |
|---|---|
| `/anvil:setup-project` | Run once per project. Asks the topology, tracker, doc locations, standards and verify command, then writes the config the skills read. |
| `/anvil:boot` | Read-only. Loads every repo's glossary and ADR folder from `layout.md`, `workspace.yaml` and `GLOSSARY-MAP.md`, and reports where they disagree. |
| `/anvil:grill` | Wrapper over Pocock's `grilling` and `domain-modeling`: loads the layout first, then sends glossary terms and ADRs to the right repo's folders. |
| `/anvil:specify` | Turns the conversation into one spec: a single file or tracker issue, with each user story an inline `### US-NN` heading. Adds Threat Model, Non-functional Requirements and Acceptance Criteria sections. |
| `/anvil:decompose` | Breaks a spec into one-repo tracer-bullet tickets with typed edges (`merge` by default, `snapshot` and `release` only with a reason), human vs agent kinds, and story coverage. |
| `/anvil:implement` | Builds work test-first in an isolated worktree or branch, runs `verify`, commits, then runs `code-review`. Ticket mode builds one ticket; spec mode orchestrates a whole spec across repos, one integration branch per repo. Human tickets are never given to an agent. The build steps live in `anvil:implementer`, which dispatched subagents run (ADR 0004). |
| `/anvil:walkthrough` | Explains a ticket or spec's committed changes with revision-pinned evidence and explicit uncertainty. `--export` saves readable files; offline interactive HTML on request. |
| `/anvil:pr` | Opens the draft PRs for a finished spec: one per repo, in merge order from the tickets' blocking edges, with developer-oriented bodies and sibling PRs linked. |
| `/anvil:standards-review` | Reviews a change against per-language standards and design profiles. Presets: Kotlin, TypeScript, Go, Rust, drafted from official documentation. You approve or reject each finding; approved ones become tickets. Never edits code. |
| `/anvil:retro` | Retro of one spec across its repos and sessions: ranks improvements to the agent's environment, reading Orbit's event history when the board has it. Writes nothing unless you ask. |
| `/anvil:ask` | Router. Shows the main flow, sends unconfigured projects to `setup-project`, and given a spec suggests the next step from its progress. |
| `/anvil:config` | Manages your machine-level library: your own language rules, design profiles and guidelines, offered next to the shipped presets. |
| `/anvil:doctor` | Validates machine and project configuration; the one validator (ADR 0006). |

## The autonomous loop

`/anvil:implement` runs the build, review, verify and fix loop (ADR 0009). The gate script, `skills/implement/scripts/gate.py`, alone decides a ticket is done: it runs the repo's `verify` command and records one JSON result under `.scratch/gate/`. It also counts fix rounds, and it fails a run that removes tests, adds skips or edits `verify` or the test config. Where the harness allows it, a Stop hook runs the same script when a marked run (`.scratch/dispatch.json`) tries to finish.

Four settings in `docs/agents/layout.md` tune it; `setup-project` asks for them (question H), which defines each one. An absent key uses its default.

| Setting | Default |
|---|---|
| `max_attempts` | `3` |
| `verify_timeout_minutes` | `30` |
| `reviewer` | `claude:opus` on Claude Code, else the harness name; recorded by `setup-project`, not read by the loop yet |
| `driver` | `native` on Claude Code, else `prose`; only the dispatcher reads it, to pick the workflow, and the Stop hook is registered whatever it says |

The loop stops and asks you only at three escalation events: a decision outside the approved spec, a gate stop (the fix-round cap, two rounds failing the same checks, a tampered `verify` or test config, or a failure no ticket owns), and a verify that cannot run. A verify past its time limit is a `blocked` result with no escalation, not a fourth event. Every other stop waits for the final report.

On Claude Code the `native` driver is `workflows/implement-loop.js` with three agent definitions in `agents/` (`implementer`, `checker`, `merger`). Codex and Devin have neither the workflow nor the hook, so they follow the `prose` driver; [`skills/harnesses.md`](skills/harnesses.md) lists each fallback. After `/anvil:pr` opens the draft PRs, run `/steward` in each repo it names to watch the PR until it is merged or closed; `/anvil:pr` prints those lines only where a `/steward` command exists.

## What `setup-project` writes

```
docs/agents/layout.md          topology, glossary and ADR paths, repos, isolation, verify command
docs/agents/domain.md          what to read before exploring (Pocock's file name)
docs/agents/issue-tracker.md   the chosen tracker's operations (Pocock's file name)
docs/agents/work-tracking.md   optional: claims, heartbeats, checkpoints and asks (Orbit only)
GLOSSARY-MAP.md                one line per repo or context: glossary and ADR paths
.agents/workspace.yaml         multi-repo only: repo names, paths, roles
AGENTS.md                      an "## Agent skills" block pointing at the above; its only home
CLAUDE.md                      when the project has one: a single pointer line to AGENTS.md, never a copy of the block
```

**Keep `GLOSSARY-MAP.md` and `layout.md` in agreement.** Pocock's skills find per-repo glossaries and ADR folders through `GLOSSARY-MAP.md`; in testing, `domain.md` alone did not move them. Anvil's own skills read `layout.md`.

## Trackers

GitHub (`gh`), GitLab (`glab`), Jira (Atlassian MCP), Linear (Linear MCP), Orbit (`orbit` CLI), local files, and `other` (you describe it). Each adapter lives in `skills/setup-project/trackers/` and defines the same operations, so skills never name a tracker. Tested on GitHub and local; Orbit is tested on a scratch board; Jira, Linear and GitLab are written but not yet exercised end to end (ISSUES-11, ISSUES-12).

**The local tracker** keeps files under `.scratch/<feature>/`: `spec.md` with inline `### US-NN` stories, and `issues/NN-*.md` tickets with typed front matter. The full schema is in `skills/setup-project/trackers/local.md`.

## Your own standards and defaults

Put your language rules, design profiles and guidelines in a library on your machine with `/anvil:config`, and `setup-project` offers them next to the shipped presets. A project names an entry; the entry's text stays on your machine and never ships in the repo. The guide, [docs/config.md](./docs/config.md), covers every key, entry type and recipe; [docs/examples/library/](./docs/examples/library/) is a working example.

## Change walkthroughs

`/anvil:walkthrough <ticket-or-spec>` explains committed changes with Observed, Inferred and Unknown claims, exact per-repo revisions, evidence citations and explicit gaps. `--export` writes `walkthrough.md` and, on request, an offline interactive `walkthrough.html` with a repository-lane change-flow diagram, evidence inspector, and pan/zoom controls. It is not a review gate and never overwrites existing files. The helper script, its model contract and its test command live beside the skill in `skills/walkthrough/`.

## Status

Version 0.4.0, alpha. The honest rule: features are either **run** (exercised end to end on a scratch or real workspace) or **re-read** (checked against their acceptance criteria only) — and the README says which.

**Run end to end:** `pr` (formerly `ship`) on a two-repo workspace with linked GitHub PRs; `specify` + `decompose` against a private GitHub repo (before the single-file spec change); implement spec mode with the `implementer` skill, including Orbit work tracking, the review loop and per-ticket `code-review`; `standards-review` once per language with planted violations; the walkthrough helper (29 tests) and live GitHub retrieval for two private PRs.

**Re-read only, never run end to end:** `implement` ticket mode; the single-file spec against real trackers; `/anvil:ask`'s spec-progress suggestion; `/anvil:retro`; `setup-project`'s standards, isolation, verify and review-policy questions in a live run.

**Not yet exercised at all:** the Jira and Linear adapters (ISSUES-11, ISSUES-12); `decompose`'s quiz in a live interactive terminal; `gh` versions without `--parent`.

The full detail — every caveat, every partial run, every unchecked body limit — is in [docs/STATUS.md](./docs/STATUS.md).

## Documentation

| Document | What it covers |
| --- | --- |
| [Configuration guide](./docs/config.md) | Machine config, the library, every key, entry type and recipe |
| [Verification status](./docs/STATUS.md) | The complete testing record: what ran, what was re-read, what is unchecked |
| [Glossary](./GLOSSARY.md) | Canonical vocabulary and the words Anvil avoids |
| [ADRs](./docs/adr/) | Durable design decisions: spec-as-one-file, opt-in standards review, the implementer skill, machine config, the one validator |
| [Agent docs](./docs/agents/) | The project configuration Anvil writes and reads |
| [Coding standards](./CODING_STANDARDS.md) | Standards for working in this repository |
| [Verification reports](./docs/verification/) | Raw evidence behind the status claims |

## License

MIT — see [LICENSE](./LICENSE).

Part of Anvil comes from Matt Pocock's [`mattpocock/skills`](https://github.com/mattpocock/skills), also MIT. His copyright and permission notice is kept in [LICENSES/mattpocock-skills.MIT](./LICENSES/mattpocock-skills.MIT), and these skills are taken or adapted from that repository under it.

- Taken as they are: `codebase-design`, `diagnosing-bugs`, `domain-modeling`, `grilling`, `handoff`, `improve-codebase-architecture`, `prototype`, `research`, `tdd`, `teach`, `to-questionnaire`, `wait-what`, `wizard`, `writing-for-agents`.
- Vendored, then edited here (`owner: anvil` in `skills.lock.json`; updates are merged, not replaced): `code-review`, `triage`, and `shape` (listed in the table below).
- Adapted, each Anvil skill beside the Upstream skill it comes from (recorded as `adapted` in `skills.lock.json`):

| Anvil skill | Upstream skill |
| --- | --- |
| `grill` | `grill-with-docs` |
| `specify` | `to-spec` |
| `decompose` | `to-tickets` |
| `retro` | `retro` |
| `setup-project` | `setup-matt-pocock-skills` |
| `ask` | `ask-matt` |
| `shape` | `wayfinder` |
| `pr` | `pr` |

---

<div align="center">

**If Anvil fits the way you work, give it a star — and set up your next project on it.**

```
/plugin marketplace add rcmendes/anvil && /plugin install anvil@anvil
```

</div>
