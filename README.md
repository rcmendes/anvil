# anvil

A sturdier setup layer for [Matt Pocock's engineering skills](https://github.com/mattpocock/skills). It does the same job with more underneath: more issue trackers, multi-repo workspaces, configurable glossary and ADR locations, specs that hold their user stories inline, and tickets with typed blocking edges.

Anvil sits beside Pocock's plugin, it does not replace it. Skills it doesn't change (`tdd`, `grilling`, `domain-modeling`, `code-review`, `prototype`, `research`, ...) are his, and anvil points at them.

## Install

Anvil is a plugin in each harness; install it, then Pocock's skills for the same harness — Anvil's skills call into them. Run `/anvil:setup-project` once per project afterwards.

### Claude Code

```
/plugin marketplace add rcmendes/anvil
/plugin install anvil@anvil
```

Pocock's skills:

```
claude plugin install mattpocock-skills@claude-plugins-official
```

To try a local checkout instead: `claude --plugin-dir /path/to/anvil`.

**Sandbox and approvals.** Skills run git writes, scripts and network calls (trackers, `gh`/`glab`/`orbit`, plugin updates), and a refused action ends the step as a blocker rather than a workaround. Let Claude Code's permission mode approve them: answer the prompts, or run headless with `--permission-mode acceptEdits` plus `--allowedTools` for the commands the skills need — `--dangerously-skip-permissions` only inside a disposable environment.

### Codex

```
codex plugin marketplace add rcmendes/anvil
codex plugin add anvil@anvil
```

Pocock's skills:

```
codex plugin marketplace add mattpocock/skills
codex plugin add mattpocock-skills@mattpocock
```

To try a local checkout instead: `codex plugin marketplace add /path/to/anvil`, then `codex plugin add anvil@anvil`.

**Sandbox and approvals.** Run with `--sandbox workspace-write --ask-for-approval on-request` (Codex's Auto preset): edits, git commits and local commands inside the workspace run on their own, while network calls and writes outside it pause for approval. `--ask-for-approval never` skips the pauses but keeps the workspace sandbox, so anything outside it is refused — widen to `danger-full-access` only inside a disposable environment. A refused action ends the step as a blocker.

### Devin

```
devin plugins install rcmendes/anvil
```

Pocock's skills (his documented Devin path is the skills.sh installer, which copies editable files — updates are manual):

```
npx skills@latest add mattpocock/skills -a devin
```

To try a local checkout instead: `devin plugins install --local /path/to/anvil` (linked to the folder, this machine only).

**Sandbox and approvals.** Devin's default permission mode refuses script runs, which several Anvil skills need (`doctor`, `setup-project`, `ship`, `standards-review`, `walkthrough` and `implement`'s standards resolver). Run with smart permission mode — `devin --permission-mode smart`, the mode the evals use; scripted runs add `--respect-workspace-trust=false` — so judged-safe commands run. Trust the workspace when Devin asks. A refused action ends the step as a blocker.

Some skills are degraded in Codex and Devin — they run documented fallbacks instead of native features. [`skills/harnesses.md`](skills/harnesses.md#degraded-skills-per-harness) lists which.

## Skills

| Skill | What it does |
|---|---|
| `/anvil:setup-project` | Run once per project. Asks the topology (single, monorepo, multi-repo), the issue tracker, and where glossaries and ADRs live, then writes the config the skills read. |
| `/anvil:boot` | Read-only. Loads every repo's glossary and ADR folder from `layout.md`, `workspace.yaml` and `GLOSSARY-MAP.md`, and reports where they disagree. |
| `/anvil:grill` | Wrapper over Pocock's `grilling` and `domain-modeling`: loads the layout first, then sends glossary terms and ADRs to the right repo's folders. |
| `/anvil:specify` | Turns the conversation into one spec: a single file or tracker issue, with each user story an inline `### US-NN` heading (no separate story files). Adds Threat Model, Non-functional Requirements and Acceptance Criteria sections. |
| `/anvil:decompose` | Breaks a spec into one-repo tracer-bullet tickets with typed edges (`merge` by default, `snapshot` and `release` only with a reason), human vs agent kinds, and story coverage (every `### US-NN` heading in the spec is the `parent` or in `delivers` of some ticket). |
| `/anvil:implement` | Builds work test-first in an isolated worktree or branch (`isolation` in `layout.md`), runs the `verify` command, commits, then runs `code-review`. Two modes: ticket mode builds one ticket (or work you describe); spec mode builds a whole spec across its tickets and repos, one integration branch per repo, and opens one draft PR per repo. Human tickets are never given to an agent. The build steps live in `anvil:implementer`, which dispatched subagents run (ADR 0004). |
| `/anvil:walkthrough` | Explains a ticket or spec's committed changes with revision-pinned evidence and explicit uncertainty. Markdown in the conversation; `--export` asks where to save readable files, with offline HTML only on request. |
| `/anvil:ship` | Opens the draft PRs for a finished spec or ticket set: one per repo, in merge order from the tickets' blocking edges, with developer-oriented bodies and sibling PRs linked. It finds a spec's tickets by their `parent` and `delivers` story ids (remote: among the spec issue's children). |
| `/anvil:standards-review` | Reviews a change (or a ref, paths, or the whole codebase with `all`) against per-language standards files and, if you opted in, design profiles (`ddd`, `hexagonal`). Presets: Kotlin, TypeScript, Go, Rust, drafted from official documentation. Produces a structured list and a ranked list with a recommended fix each; you approve or reject each finding, approved ones become tickets, and it never edits code. `setup-project` asks which languages and design profile to use. |
| `/anvil:retro` | Retro of one spec across its repos and sessions: ranks improvements to the agent's environment under the stock `retro`'s categories plus Spec and decomposition. Reads Orbit's event history per ticket when the Board has it, otherwise comments and session logs. Writes nothing unless you ask. |
| `/anvil:ask` | Router. Shows Anvil's main flow and where a Anvil skill replaces a stock one, sends no-layout projects to `/anvil:setup-project`, and given a spec suggests the next step from its progress (no tickets: decompose; open frontier: implement; all done: ship, then retro). Reroutes `wayfinder` to specify and `triage` and `diagnosing-bugs` to implement; `/ask-matt` covers the rest. |

## Your own standards and defaults

Put your own language rules, design profiles and guidelines in a Library on your machine with `/anvil:config`, and `/anvil:setup-project` offers them next to the shipped presets. The guide, `docs/config.md`, covers every key, entry type and recipe; `docs/examples/library/` is a working example.

## Change walkthroughs

`/anvil:walkthrough <ticket-or-spec>` explains committed changes in the conversation, with Observed, Inferred and Unknown claims, independent flows, exact per-repo revisions, evidence citations and explicit gaps. It also accepts explicit GitHub PR URLs or local Git comparison references. It is optional, does not change tracker status, and is not a review gate or deployment snapshot.

Add `--export` to choose where to save `walkthrough.md`; supply a destination to skip that question. Request HTML to add an offline interactive `walkthrough.html` with a repository-lane change-flow diagram, evidence inspector, movable and resizable step cards and repository lanes, automatic lane containment, filters, reading view, and pan/zoom controls. Models, excerpts and raw evidence are not exported without a separate request. Existing files are never overwritten automatically. Internal working files are private scratch material, not another tracker or run database.

The original standard-library helper lives in `skills/walkthrough/scripts/walkthrough.py`. It collects committed local Git evidence or GitHub PR metadata/diffs, validates the authored model and renders both formats. Python 3.9+ and Git are required; GitHub retrieval requires `gh`. Other hosts use local Git evidence for now. Run its tests with `python3 -B -m unittest discover -s skills/walkthrough/tests -v`. The model contract and helper limitations live beside the skill in `model.md`.

## What `setup-project` writes

```
docs/agents/layout.md          topology, glossary and ADR paths, repos, `isolation` (worktree or branch), `verify` command (read by anvil skills)
docs/agents/domain.md          what to read before exploring (Pocock's file name)
docs/agents/issue-tracker.md   the chosen tracker's operations (Pocock's file name)
docs/agents/work-tracking.md   optional: claims, heartbeats, checkpoints and asks for `implement` (Orbit only); absent means work tracking is off
GLOSSARY-MAP.md                one line per repo or context: glossary and ADR paths
.agents/workspace.yaml         multi-repo only: repo names, paths, roles
AGENTS.md                      an "## Agent skills" block pointing at the above; its only home
CLAUDE.md                      when the project has one: a single pointer line to AGENTS.md, never a copy of the block
```

**Keep `GLOSSARY-MAP.md` and `layout.md` in agreement.** Pocock's skills find per-repo glossaries and ADR folders through `GLOSSARY-MAP.md`; in testing, `domain.md` alone did not move them. Anvil's own skills read `layout.md`.

## Trackers

GitHub (`gh`), GitLab (`glab`), Jira (Atlassian MCP), Linear (Linear MCP), Orbit (`orbit` CLI), local files, and `other` (you describe it). Each adapter lives in `skills/setup-project/trackers/` and defines the same operations, so skills never name a tracker. Tested on GitHub (native sub-issues and `--blocked-by`) and local; Jira and Linear are included but not yet tested here. Orbit is tested on a scratch Board. GitLab is written from the `glab` docs and untested.

## The local tracker

Files under `.scratch/<feature>/`: `spec.md` (the whole spec, with user stories as inline `### US-NN` headings) and `issues/NN-*.md`. There is no `stories/` folder. Every ticket carries front matter (`id`, `type`, `status`, `kind`, `repo`, `spec`, `parent`, `delivers`, `blocked_by` with edge types, `after`, `ships_with`, `related`, `touches`, `labels`, `assignee`, `updated_at`). The full schema is in `skills/setup-project/trackers/local.md`.

## How Anvil organizes work

Anvil is skill-only: there is no CLI, run directory, state file or gate. The tracker is the source of truth for specs and tickets, and the project configuration under `docs/agents/` is the source of truth for how the skills should read them.

**Project config.** Run `/anvil:setup-project` once per project. It asks for topology, tracker and documentation locations, then writes `docs/agents/`. It also detects a verification command per repo and asks you to confirm it as `verify` in `layout.md`.

**Tickets.** GitHub, GitLab, Jira, Linear and Orbit tickets stay in their tracker. Point the matching adapter at the repo, project or Board and Anvil reads them there. Keep the label and status names consistent with the adapter's `names` configuration. Local-tracker tickets live directly under `.scratch/<feature>/` in the layout described above.

**Implementation.** `/anvil:implement` works from the spec and tickets themselves, using isolated worktrees or branches rather than run directories or persistent state files.

## Status

Walkthrough: 29 helper tests pass on scratch Git repositories, covering single/multi-repo evidence, no-PR work, dirty-tree exclusion, invalid refs/models, source excerpts, partial coverage, binary omissions, optional diagram labels, Markdown/HTML escaping, export/symlink refusal, CLI output/export and offline JavaScript syntax. Live GitHub retrieval succeeded for two linked private PRs in separate repositories: full diffs and fixed revisions were collected, four committed source excerpts were checked locally, and a deliberately partial two-flow cross-repository model validated and rendered to Markdown/HTML in private scratch storage. Browser inspection of the exported HTML confirmed the repository lanes, cross-repository Unknown connection, concise step cards, evidence inspector, repository collapse/expand with real pointer clicks, individual card and repository-lane dragging with live connection updates, card edge resizing with hover/focus-revealed corner controls, repository-lane edge resizing, automatic lane resizing around member cards, keyboard movement/resizing, inspector pointer controls and layout reset, search/status/repository filters, flow navigation, reading fallback, visible pan controls, zoom/fit, expand/restore and theme switching. Initial browser inspection also found a double-escaping defect, fixed with a failing-then-passing regression test. A full interactive skill run with tracker intake and export prompts remains untested; the live test used explicit PRs and the helper directly. Revision movement remains mock-tested. Source/excerpt verification cannot establish semantic correctness or deployment compatibility.

Version 0.3.0. Tested by running the skills headless against a scratch two-repo workspace and a private GitHub repo. `ship` was exercised end to end on a scratch two-repo workspace: local tracker, merge edge between repos, a `ships_with` group and an open human-ticket blocker, producing two linked draft PRs on GitHub. Written and re-read against their acceptance criteria, but never run end to end: `/anvil:implement` in ticket mode and in spec mode, `setup-project`'s new isolation, verify and work-tracking questions, and the shape of `orbit capabilities --json` for `lease`. `specify` and `decompose` were run headless in one resumed session against a private GitHub repo, before the single-file change: the spec, three stories (then separate issues), three tickets, blocked-by links (native) and labels were all created by the skills, with the quiz answered turn by turn; the artifacts were then deleted. The single-file spec (stories inline in `spec.md` or the spec issue body), the GitHub and GitLab adapter changes for it, and the glossary check have NOT been run against real trackers; they were only re-read against their acceptance criteria. GitHub's body limit is unverified (believed ~65,536 characters; GitHub's docs do not state it). GitLab's is about 1,000,000 characters, from GitLab's docs. The old layout (a spec holding links to separate story files or issues) is not supported and is not migrated. Not yet tested: `decompose`'s quiz in a live interactive terminal, the Jira and Linear adapters, and `gh` versions without `--parent` (the adapter describes a body-line fallback). The Orbit adapter records `Body limit: none`, read from Orbit's source and not tested against a Board, and was updated for the single-file spec (spec as `epic`, tickets as `task`) without a run. The Jira, Linear and `other` adapters record no body limit yet, so `specify` skips the size check for them (ISSUES-11, ISSUES-12); Jira's ~32k limit is unchecked. `decompose` reads `../specify/story-format.md`; this relative cross-skill path has NOT been verified in a running plugin. `standards-review` was run once per language on a scratch repo with planted violations; results and method are in `docs/verification/standards-review/`. Caveats: the `ddd` and `hexagonal` profiles were run only in Kotlin and TypeScript; nothing was run on a real project; the owner has not reviewed the four presets; `setup-project`'s Standards section and `boot`'s check were re-read only. The Orbit adapter's four stock-skill sections (Conventions, publish, fetch, Wayfinding operations) and `setup-project`'s refresh of them were re-read against their acceptance criteria only; stock `to-tickets`, `triage` and `wayfinder` have NOT been run against them (ISSUES-61). The Orbit adapter's "record delivery" and "link artifact" operations were run with the `orbit` CLI on a scratch Board; `ship`, `specify` and `grill` using them were re-read only (ISSUES-66). `/anvil:retro` and the Orbit "event history" operation were checked on a scratch Board with planted events (request-changes, repeat submit, ask, takeover, reopen) by reading the real `orbit history` output; the skill was re-read against its acceptance criteria only, and has NOT been run end to end, on the local tracker, or against session logs (ISSUES-69). Orbit lists no history capability, so "event history" is gated on `workflow`. The Orbit work-tracking operations "claim without overlap", "submit" and "review verdict" were run with the `orbit` CLI (0.18.0) on a scratch Board: overlapping `touches` were never held at once, a submitted ticket kept blocking its overlaps, request-changes returned it, the `max_attempts` cap sent it to `needs_human`, and approval closed it. `implement` spec mode using them was re-read only; a Board whose workflow has no review loop was checked only through `orbit capabilities --json` (the `minimal` template lists no `submit`), and the merge-then-done path on it was not run (ISSUES-65). `/anvil:ask` was re-read against its acceptance criteria only; its spec-progress suggestion has NOT been run against a real Board or the local tracker (ISSUES-70). `setup-project`'s review policy rules (question F2, `skills/setup-project/trackers/orbit.policy-rules.md`) were checked by applying the four rules to a scratch Board's `config.toml` and running `orbit submit` and `orbit review` against them: a self-approve and a self-request-changes were refused with `POLICY_VIOLATION` (`distinct_from`), an approval on a ticket moved to review with `orbit transition` and no evidence was refused (`require_properties`), and the third request-changes under a cap of 2 returned `needs_human`. The setup question and the diff-then-append write were re-read only, never run in `/anvil:setup-project`, and nothing was run on a Board that already has other policy rules (ISSUES-68). Spec mode with the `implementer` skill (ADR 0004) was run once end to end on a scratch repo with the local tracker and worktree isolation, a three-ticket spec: all three subagents loaded `anvil:implementer` with no refusal and every ticket merged. That run skipped the pre-merge `code-review`, never called `tdd`, leaked one implementer's files into the main checkout and returned one empty report; the skill text was tightened for each. It was then compared with Pocock's `implement` and `implement-spec`, and six rules were adopted: the per-ticket review checks the ticket, not the spec; no second `code-review` after fixes; the orchestrator does no hands-on work; the implementer checks its base, names checks that skip without untracked material, and reports the test seams it picked; frontier tickets that share a file run one after the other. A second scratch run, with Orbit, work tracking and a two-ticket spec whose tickets share a file, then ran it end to end: both implementers loaded `anvil:implementer`, used `tdd` with a failing check first, checked their worktree and base; each per-ticket `code-review` ran to the end with the ticket as its spec; the shared file sequenced the tickets; Orbit submit and approval closed both. It also found the repo missing from the Board's members (so `claim --worktree` failed with `NOT_A_REPOSITORY`), the worktree named by key instead of Orbit's `id`, a report without its submit, no verify rule in spec mode, and `git branch -d` refusing merged ticket branches; those fixes (`setup-project`'s Board members step, the claim-in-worktree fallback, the report's submit line, spec mode's verify and merge-worktree rules, keeping ticket branches) were re-read only and NOT re-run. In that first run, work tracking and the review loop were not exercised; re-dispatch (on findings, an answer or a conflict) has still not happened in any skill run; the same-name re-dispatch in Orbit was run with the `orbit` CLI (0.19.1) on a scratch Board: after a request-changes verdict and after an ask and answer, a plain `orbit claim` (without `--worktree`, on a Board with no policy rules) by the original implementer renewed its lease, and a resubmit then approval closed the ticket (ISSUES-82).

Gaps (Pocock's `grilling`, `to-spec` and `to-tickets`, run headless against a scratch monorepo with custom glossary and ADR paths, `GLOSSARY-MAP.md` and the local tracker): none in where they write. Glossary terms and ADRs went to the per-context paths in `GLOSSARY-MAP.md`, and the spec, `US-NN` story files, `issues/NN-*.md` tickets and `README.md` table went under `.scratch/<feature>/` in the shape `issue-tracker.md` describes. This held only with `CLAUDE.md` pointing at `docs/agents/`; runs without that pointer were not tried. Minor: `to-tickets` repeats `blocked_by` and `status` in the ticket body as well as the front matter, and may leave a story with no ticket that finishes it.

## License

Anvil is MIT licensed (see `LICENSE`). `specify` and `decompose` are adapted from Matt Pocock's `to-spec` and `to-tickets` (MIT License); each says so at the top.
