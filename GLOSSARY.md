# Anvil

A setup layer over Matt Pocock's engineering skills that adds multi-repo workspaces, more issue trackers, and specs broken into one-repo tickets.

## Language

### Harnesses

**Harness**:
The agent program that loads Anvil's skills and runs them for the user: Claude Code, Codex or Devin.
_Avoid_: client, host, agent, IDE

### Specifying

**Spec**:
The one document that describes a feature: a single file (local `spec.md`) or a single tracker issue, holding its user stories inline.
_Avoid_: PRD, feature doc

**Story**:
What one **Actor** gets, written as a `### US-NN <title>` heading inside the spec's User Stories section, with a `Repo: <name>` line in multi-repo workspaces. It has no status and no file or issue of its own; tickets, not stories, are what gets built.
_Avoid_: user story file, story issue, requirement

**Acceptance criterion**:
One checkable condition a story must meet, with an id (`AC-NN`) unique within its story. The loop's final report shows evidence for each id.
_Avoid_: requirement, done item

**Actor**:
Who a story is written for: the "As a" part of a story.
_Avoid_: user, persona, role

### Implementing

**Ticket mode**:
Implementing one ticket, or a piece of work from the conversation, directly in one branch.
_Avoid_: single mode, simple implement

**Spec mode**:
Implementing a whole spec by orchestrating its tickets, each built by an **Implementer**, across every repo the spec touches.
_Avoid_: implement-spec, orchestration mode

**Implementer**:
The worker that builds one ticket from a brief, test-first, and commits it. It never asks the user and never reviews its own work; whoever dispatched it does.
_Avoid_: worker, builder, sub-agent

**Integration branch**:
The branch in one repo where a spec's finished tickets for that repo are merged; a multi-repo spec has one per repo.
_Avoid_: feature branch, spec branch

**Frontier**:
The tickets of a spec whose blockers are all satisfied, so they can start now.
_Avoid_: ready queue, next tickets

**Isolation**:
How a workspace keeps tickets apart: a separate worktree per ticket, or a new branch per ticket in one checkout, taken one at a time. Working on the current branch is a one-run override, never an isolation.
_Avoid_: checkout mode, branch strategy

**Work tracking**:
Optional tracker features that record a ticket's progress while it is being built (claims, leases, checkpoints, questions to a human); off unless the project's tracker supports them and the user opted in.
_Avoid_: Orbit extras, lease mode

**Verify command**:
The one command per repo that proves a change is green (typecheck and tests).
_Avoid_: test command, CI command

**Autonomous loop**:
The stretch from the user's dispatch of approved work to its final report, in which tickets are built, reviewed, verified and fixed without the user, who is called in only for an **Escalation**.
_Avoid_: agent loop, auto mode, Ralph loop

**Gate script**:
The one script that runs a repo's **Verify command** and decides whether a ticket is done, counting attempts and noticing rounds that make no progress. A pass the script did not record does not count.
_Avoid_: quality gate, verify hook

**Escalation**:
One of three events that stops the **Autonomous loop** to ask the user: a decision outside the approved spec, a stop by the **Gate script** that has a reason to ask (attempts used up, no progress, a tampered gate, or an integration failure no ticket owns), or a verify that cannot run at all.
_Avoid_: interruption, blocker

### Standards review

**Standards file**:
A document of rules for one programming language or one design profile. Anvil ships some as presets; a project may supply its own.
_Avoid_: style guide, lint config

**Rule**:
One entry in a standards file: a stable id, the rule in one sentence, why it exists, and a severity of hard or judgement.
_Avoid_: check, guideline

**Preset**:
A standards file for a language or a design profile that any project on the machine can use, either shipped and maintained by anvil or added by the user to their **Library**. A project's own custom file is not a preset.
_Avoid_: default rules, built-in

**Library**:
The user's own presets and guidelines, kept on their machine outside any project, in a fixed folder structure. It holds preferences, not project knowledge: a project names the entries it uses and never carries them.
_Avoid_: global config, preset folder, user settings

**Machine config**:
Everything anvil keeps on the user's machine outside any project: the machine defaults and the Library. It is optional, and nothing requires it.
_Avoid_: global config, user settings

**Machine default**:
The user's preferred answer to a setup question, kept on their machine and offered as the recommendation whenever a project is set up. The project may choose otherwise.
_Avoid_: global config, global setting, preference

**Guideline**:
A prose file in the Library that says what to use and what to avoid for a stack or a set of conventions, in fixed sections and without rule ids or severities.
_Avoid_: guide, coding guideline doc

**Design profile**:
A language-agnostic standards file for a design stance the project chose: an architectural style (such as ports and adapters) or a design pattern. A project opts in; none applies by default.
_Avoid_: architecture style, pattern pack

**Finding**:
One place where the code breaks a rule, reported with the rule id, the location and the quoted lines, and ranked with a recommended fix. The user approves or rejects it.
_Avoid_: violation, issue

### Explaining changes

**Change walkthrough**:
An evidence-backed explanation of how a ticket or spec changes the system, distinguishing observed behavior, inferences and unknowns. Independent flows need not have a shared execution order.
_Avoid_: history, review

**Flow explanation**:
An explanation of how the system works at a particular revision, rather than what one change alters.
_Avoid_: change walkthrough

### Upstream skills

**Upstream**:
Matt Pocock's `mattpocock/skills` repository, the source of every skill Anvil carries from him.
_Avoid_: stock, Pocock's plugin

**Vendored skill**:
A copy of an **Upstream** skill folder under its upstream name, recorded in the **Lock file**'s `skills` with its owner, upstream path, the **Upstream** commit it came from and its content hash (plus `pending` while an update has an unresolved conflict). An **Adapted skill** is not recorded there under its own name.
_Avoid_: copied skill, forked skill

**Anvil-owned skill**:
A **Vendored skill** Anvil has edited. From the first edit it is Anvil's, and an update reconciles Anvil's edits with **Upstream**'s changes instead of overwriting them.
_Avoid_: patched skill, modified copy

**Adapted skill**:
An Anvil skill written from an upstream one, usually under a different name (`specify` for `to-spec`) but not always (`retro` for `retro`); the **Lock file**'s `adapted` map and the README map each pair, by name only, with no commit. One that only adds anvil context to the upstream skill is a wrapper (`grill`); that is a kind of Adapted skill, not a separate thing.
_Avoid_: alias

**Lock file**:
The one file (`skills.lock.json`) with three parts: `skills`, one entry per **Vendored skill** (owner, upstream path, **Upstream** commit, content hash, optional `pending`); `adapted`, a map from each **Adapted skill** to its upstream skill's name; and `licenses`, the upstream licence texts with their hashes.
_Avoid_: manifest, version file

### Retro

**Retro**:
A look back over one spec, across all its repos and sessions, that ranks improvements to the agent's environment (not the code), built from the tracker's event history when it has one and from comments and session logs otherwise. It presents a list and writes nothing unless asked.
_Avoid_: post-mortem, review
