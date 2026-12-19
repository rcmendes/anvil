---
name: specify
description: "Turn the current conversation into one spec with its user stories inline, check it against the glossary and the tracker's size limit, and publish it to the project's issue tracker. No interview, only synthesis."
disable-model-invocation: true
triggers: [user]
---

# Specify

When a Claude feature this skill names is missing or unusable in your harness — no Skill tool, no multiple-choice tool, no parallel sub-agents, or a refused action — follow the fallback in [the capability map](../harnesses.md) (ADR 0007).

Take the current conversation and codebase understanding and produce a spec. Do NOT interview the user; synthesize what you already know. If the conversation is too thin to fill a section, say which and stop.

Adapted from mattpocock/skills (`to-spec`), MIT License.

## Read first

- `docs/agents/layout.md`: topology, glossary and ADR paths, the repos. If missing, tell the user to run `/anvil:setup-project` and stop.
- `docs/agents/domain.md`: which glossaries and ADRs to read. Use their vocabulary in the spec and respect the ADRs in the area.
- `docs/agents/issue-tracker.md`: the tracker's settings and operations (create, link, fetch). Follow them by name.

## Process

1. Explore the code the feature touches, in every repo it touches, if you haven't already.
2. Sketch the **seams** the feature will be tested at. Prefer existing seams, and the highest one possible; the ideal number is one. Check with the user that they match their expectations.
3. Write the spec with its stories inline (templates below).
4. Run the self-check, fix what fails.
5. Publish through the tracker adapter and report where the spec lives and that its stories are inside it.

## Stories live in the spec

Stories are not separate files or issues. Each is a heading inside the spec's `## User Stories` section; tickets are the only child issues.

```md
### US-01 <plain title>
Repo: <name>

**As a** <actor>, **I want** <feature>, **so that** <benefit>.

Edge cases, constraints or examples specific to this story. Omit when empty.
```

- Ids are `US-NN`, numbered from `01`, stable once published (tickets reference them).
- The `Repo: <name>` line is for multi-repo workspaces only: the repo whose behaviour the story changes. A story spanning two repos is split into one per repo. Single-repo: omit the line.
- No status. Progress lives on tickets.
- Marking follows `story-format.md`.

Write a long list that covers every aspect of the feature. One behaviour per story; split a story that needs "and".

## Story format reference

Read `story-format.md`, in this skill's folder (`skills/specify/`), before writing stories. It holds the highlight convention and the glossary check; `decompose` reads the same file as `../specify/story-format.md` so the two cannot drift. If it cannot be read, say so and stop.

## Spec template

Write `.scratch/<feature>/spec.md` (local) or the spec issue body (remote). One file or one issue; no `stories/` folder, no child story issues. Pocock's sections stay; the three marked NEW are required.

```md
## Problem Statement
The problem, from the user's perspective.

## Solution
The solution, from the user's perspective.

## User Stories
### US-01 <title>
...

## Implementation Decisions
- Modules to build or change, and which repo each lives in
- Interfaces that change
- Architecture, schema, API contracts, specific interactions

## Testing Decisions
- What a good test is here (external behaviour only)
- Seams under test, and what each catches and misses
- Prior art in the codebase

## Threat Model            (NEW)
Assets, actors and trust boundaries, abuse cases, and the mitigation for each.

## Non-functional Requirements   (NEW)
Performance, availability, consistency and idempotency, observability, data retention and privacy, migration and rollback, compatibility.

## Acceptance Criteria     (NEW)
- [ ] US-NN AC-NN Verifiable criterion that, with the others, means the feature is done

## Out of Scope

## Further Notes
```

Rules for the body:

- No file paths or code snippets in decisions; they go stale. Exception: a snippet from a prototype that encodes a decision more precisely than prose (state machine, schema, type shape). Keep only the decision-rich part and say it came from a prototype.
- Multi-repo: name the repo for every module and interface.
- Every acceptance criterion starts with its story's id and an `AC-NN` id, numbered from `AC-01` and unique within that story (`- [ ] US-02 AC-01 ...`).
- The `## User Stories` section contains only story headings and their bodies, no other prose.

## Self-check before publishing

- Every story has a unique `US-NN` heading and a plain title; no story has a status.
- Every actor is bold and every glossary term italic, in every occurrence inside a story (`story-format.md`).
- Every acceptance criterion follows the id rule above: read each one against it (story id that exists, then `AC-NN`; an `AC-NN` that repeats within a story, or a missing id, fails) and fix the draft.
- The three NEW sections are present and not empty. Write "None, because <reason>" instead of leaving one blank.
- Acceptance criteria check, below: a fresh-context sub-agent flags criteria it could not verify without the conversation.
- Every module in Implementation Decisions names its repo, and every story has a `Repo:` line (multi-repo only).
- Glossary check, as `story-format.md` defines it. Advisory: list its findings in the final report, never block on them, never edit a glossary.
- ADR conflict check, below. Like the size check, this one blocks.
- Size check, below. Unlike the glossary check, this one blocks.

The ADR conflict check and the acceptance criteria check run before "create spec", whichever tracker adapter the project uses.

## ADR conflict check

Read the ADR folders of every repo or context that the spec's Implementation Decisions name, taking the paths from `layout.md` and `GLOSSARY-MAP.md`, not only the root `docs/adr/`. `layout.md` alone is enough for a single-repo project; `GLOSSARY-MAP.md` adds the other repos and contexts of a workspace.

- A decision that contradicts an ADR must say so in the spec, with a repo-qualified ID: "Contradicts api/ADR-0003, because...". The general form is "Contradicts <repo>/ADR-NNNN, because <reason>", where `<repo>` is the repo name (the context name in a single-repo project).
- A contradiction the spec does not state: stop. Publish nothing. Report it and name the ADR with its repo, then say the decision or the ADR must change, or that the user can keep the decision and state the contradiction with a reason. Which one is the user's call.
- `specify` never writes or supersedes an ADR. To reopen one, point the user to `/anvil:grill` or `domain-modeling`.
- With no ADR folder or no ADRs (greenfield), the check passes; do not mention missing folders as a problem.

## Acceptance criteria check

Before publishing, give a fresh-context sub-agent (not a fork of this conversation) only the draft spec body, as text, never a tracker reference: nothing is published yet, and it must not read the conversation or the codebase to fill a gap. It returns each acceptance criterion it could not verify without the conversation, with the reason. Without a sub-agent, follow the capability map's fallback for a fresh-context check.

- For each criterion it returns, rewrite it so the draft states what is needed to verify it, then continue. Use only facts the conversation states. When a threshold, value or condition is missing from it, do not invent one: say which and stop. Rewritten criteria are not checked again; that is a known limit, so do not ask the sub-agent twice. Rewrites change the body's length, so measure the size check after the rewrites.

## Size check

Read the body limit from `docs/agents/issue-tracker.md`: the adapter records it on its own line, exactly `Body limit: <N> characters` or `Body limit: none`. Measure the finished spec body in characters.

- Over the limit: stop. Publish nothing. Tell the user the length, the limit, and that the spec must be shortened or split; never truncate.
- Within 10% of the limit: publish, and warn with the length and the limit.
- `Body limit: none`, or no such line (for example Jira, Linear, `other`): skip the check and tell the user it was skipped. A note that the number is unverified does not change the check.

## Publish

Follow the operations in `issue-tracker.md`: "create spec" for the spec only. Report the spec reference, then the glossary findings, then any size warning. Do not close or modify any pre-existing parent issue.

Then link the ADRs, research notes and prototypes written during this conversation (grilling included) from the new spec with the optional operation "link artifact" (gated as in `skills/setup-project/trackers/README.md`, "Optional operations"). Without it, skip.

End the report by recommending that the user break the spec into tickets by running `/anvil:decompose <spec ref>` (Codex: `$anvil:decompose <spec ref>`). Show the command in a code block, replacing `<spec ref>` with the published spec reference. This next skill is user-only: do not ask whether to run it, invoke it, or dispatch it to an agent.
