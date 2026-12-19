---
name: decompose
description: "Break a spec and its user stories into tracer-bullet tickets, one repo per ticket, each declaring typed blocking edges, and publish them to the project's issue tracker."
disable-model-invocation: true
triggers: [user]
---

# Decompose

When a Claude feature this skill names is missing or unusable in your harness — no Skill tool, no multiple-choice tool, no parallel sub-agents, or a refused action — follow the fallback in [the capability map](../harnesses.md) (ADR 0007).

Break a spec into **tickets**: tracer-bullet vertical slices, each in one repo, each declaring the tickets that block it. A story is what the user gets; a ticket is what one agent builds in one repo, so a story that spans repos becomes several tickets.

Adapted from mattpocock/skills (`to-tickets`), MIT License.

## Read first

- `docs/agents/layout.md`, `docs/agents/domain.md`, `docs/agents/issue-tracker.md`. If one is missing, tell the user to run `/anvil:setup-project` and stop.
- The spec, and its stories: every `### US-NN` heading in its `## User Stories` section (local `.scratch/<feature>/spec.md`, or the spec issue body via the tracker's fetch). Stories are not separate files or issues. Do not claim there are no stories until you have read that section. With no spec (a plain conversation or a bare issue), work from that and say so.
- `../specify/story-format.md` (the highlight convention and the glossary check). If it cannot be read, say so and stop.

## Process

1. **Explore** the code in every repo the stories touch, if you haven't. Use the glossary vocabulary in titles and bodies, and respect ADRs in the area. Look for prefactoring: "make the change easy, then make the easy change."
2. **Draft the tickets** with these rules:
   - Each ticket cuts a narrow but COMPLETE path through every layer of its repo (schema, API, UI, tests): vertical, not a layer. A completed ticket is verifiable on its own.
   - A ticket fits one fresh context window and touches exactly one repo (`layout.md` names them); in a multi-repo workspace, set it from the story's `Repo:` line.
   - Prefactoring comes first.
   - Every ticket has a `parent` story (its main one, by story id such as `US-01`, read from the spec's `### US-NN` headings), except pure prefactoring. A ticket that also completes other stories lists them in `delivers`; don't split a ticket to give each story its own.
   - `delivers` also lists every acceptance criterion the ticket delivers, as `US-NN/AC-NN` (defined in the tracker adapter contract, `skills/setup-project/trackers/README.md`). Still list the bare story id of each other story the ticket completes; a criterion id alone does not say the whole story is done.
3. **Give each ticket its edges**, each with a type. **Default to `merge`**, in one repo or across repos; use another type only when its condition holds and you can say why in the ticket:
   - `merge` (default): downstream waits for the upstream merge.
   - `snapshot`: downstream may start from a built, pinned pre-release of upstream. Use only when the upstream repo publishes snapshot builds and the downstream repo pins them (ask the user or read the repo's build and release setup). "Different repo" alone is not a reason.
   - `release`: downstream needs a released, versioned artifact (a published package or image). Use only when the downstream cannot work against an unreleased build. "Web calls the API" is not a reason.

   Soft links only where they apply: `after` (do later if cheap; not a blocker), `ships_with` (a group whose PRs must merge together), `related` (read together, no order). A ticket with no blockers can start now.
4. **Give each ticket a kind**: `agent` (an implementer can do it) or `human` (credentials, an infra apply, manual config, a decision, a console click). Give every human ticket a one-line reason and a checklist of the manual steps.
5. **Wide refactors are the exception to vertical slicing.** One mechanical change (rename a column, retype a shared symbol) whose blast radius fans across the code can't land green as one slice. Sequence it as expand, migrate in batches sized by blast radius (each blocked by the expand), then contract (blocked by every batch).
6. **Quiz the user.** Present a numbered list: title, kind, repo, parent story, `blocked_by` with edge types, and what it delivers end to end. Ask these as three separate questions, one at a time, and wait for each answer:
   1. Is the granularity right?
   2. Does each ticket depend only on tickets that gate it?
   3. Should any be merged or split?

   Iterate until they approve.
7. **Publish** through the operations in `issue-tracker.md`, blockers first so edges can reference real ids. Follow the adapter's own publishing rules (a batch plan, an approval step) as it states them.

## Ticket content

Local tickets use the front matter in `issue-tracker.md`, plus `delivers: [<story ids>]` (omit when empty) even if that file predates it, (`type: ticket`, `status: todo`, `kind`, `repo`, `spec`, `parent`, `delivers`, `blocked_by`, `after`, `ships_with`, `related`, `touches`, `updated_at`), then the body. Remote tickets carry the same content through the adapter's operations: `repo`, `parent` and `delivers` through `ticket fields`, edges through the link operations, kind through `set kind`. When you write or refresh `.scratch/<feature>/README.md`, read it first and follow its rule in `issue-tracker.md`: rewrite only the generated table, never the whole file.

```md
## What to build
The end-to-end behaviour this ticket makes work, from the user's perspective, not a layer list.

## Acceptance criteria
- [ ] Criterion 1
- [ ] Criterion 2
```

The body is these two sections and nothing before the first heading. Story ids, repo and edges stay out of it: they are fields and links, and a body copy goes stale. The one exception is the reason a `snapshot` or `release` edge needs (step 3), written at the end.

Marking follows `story-format.md`. Ticket titles stay plain text.

Ticket checks are the checks that prove this ticket done beyond the repo's verify command (a command to run, a state to observe). Write them only when the `ticket checks` operation applies; they do not replace the acceptance criteria.

Set `touches` only when you know the expected paths (relative to the ticket's repo; a directory covers its children): derive them from the repo's layout and the spec, as the paths the ticket's slice is expected to edit. Set it through the adapter's `touches` operation. Keep paths and code snippets out of the body; they go stale. Exception: a prototype's decision-rich snippet (state machine, schema, type shape), noted as coming from a prototype.

## Self-check before publishing

- No cycles: following `blocked_by` from any ticket never returns to it.
- Every `blocked_by` id exists; every edge type is `snapshot`, `merge` or `release`. Every `snapshot` or `release` edge has its reason written in the ticket.
- Every agent ticket has a `repo` from `layout.md`; every human ticket has a checklist.
- For each `### US-NN` story in the spec, its id appears as the `parent:` or in the `delivers:` list of some ticket's fields (front matter on the local tracker, `ticket fields` elsewhere). Prose like "this also delivers US-04" does not count. List each story with the ticket that covers it, and fix any that has none.
- For each acceptance criterion in the spec, its `US-NN/AC-NN` id appears in the `delivers:` list of some ticket's fields. Name any criterion no ticket delivers, and fix it by adding the id to the ticket that builds it or adding a ticket. A ticket that completes a story other than its `parent` lists that story's bare id as well.
- Glossary check, as `story-format.md` defines it, run over each ticket body.
- A ticket that needs something another ticket builds (an endpoint, a client method, an event, a schema) is blocked by it, directly or through others. Check this one by reading: nothing else will.

## Publish

After publishing, list the tickets in a buildable order (blockers first), each with its repo and edges. Report the glossary findings after the list. Do not close or modify the spec.

End the report by recommending that the user build the tickets by running `/anvil:implement <spec ref>` (Codex: `$anvil:implement <spec ref>`). Show the command in a code block, replacing `<spec ref>` with the spec reference; if working without a spec, use the first ready agent ticket's reference instead. If no agent ticket is ready, explain what must unblock one before recommending the command. This next skill is user-only: do not ask whether to run it, invoke it, or dispatch it to an agent.
