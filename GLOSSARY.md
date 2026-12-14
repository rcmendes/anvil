# Bedrock

A setup layer over Matt Pocock's engineering skills that adds multi-repo workspaces, more issue trackers, and specs broken into one-repo tickets.

## Language

### Specifying

**Spec**:
The one document that describes a feature: a single file (local `spec.md`) or a single tracker issue, holding its user stories inline.
_Avoid_: PRD, feature doc

**Story**:
What one **Actor** gets, written as a `### US-NN <title>` heading inside the spec's User Stories section, with a `Repo: <name>` line in multi-repo workspaces. It has no status and no file or issue of its own; tickets, not stories, are what gets built.
_Avoid_: user story file, story issue, requirement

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

### Standards review

**Standards file**:
A document of rules for one programming language or one design profile. Bedrock ships some as presets; a project may supply its own.
_Avoid_: style guide, lint config

**Rule**:
One entry in a standards file: a stable id, the rule in one sentence, why it exists, and a severity of hard or judgement.
_Avoid_: check, guideline

**Preset**:
A standards file that bedrock ships and maintains, for a language or a design profile.
_Avoid_: default rules, built-in

**Design profile**:
A language-agnostic standards file for a design stance the project chose, such as a rich domain model or ports and adapters. A project opts in; none applies by default.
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

### Retro

**Retro**:
A look back over one spec, across all its repos and sessions, that ranks improvements to the agent's environment (not the code), built from the tracker's event history when it has one and from comments and session logs otherwise. It presents a list and writes nothing unless asked.
_Avoid_: post-mortem, review
