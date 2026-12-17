---
name: ask
description: "Ask which skill or flow fits your situation. A router over Anvil's skills and the stock ones: shows Anvil's main flow, says where a Anvil skill replaces a stock one, and given a spec suggests the next step. Use when you don't remember which skill to run."
disable-model-invocation: true
triggers: [user]
---

# Ask

When a Claude feature this skill names is missing or unusable in your harness — no Skill tool, no multiple-choice tool, no parallel sub-agents, or a refused action — follow the fallback in [the capability map](../harnesses.md) (ADR 0007).

You don't remember every skill, so ask. Read-only: it changes no file and runs no skill; it names the next one for you to run.

Adapted from mattpocock/skills (`ask-matt`), MIT License.

Before stating what a skill does or suggesting a step be skipped, read that skill's `SKILL.md`: the summaries here are for orientation only.

## 1. Is the project set up?

Check that `docs/agents/layout.md` exists. If it does not, the next step is `/anvil:setup-project`: say so, name no other step, and stop.

## 2. Given a spec, suggest the next step

If the user names a spec, read its progress through `docs/agents/issue-tracker.md` and nothing else (no session logs, no repo state). Expand the spec to its tickets as `/anvil:pr` step 1 does, with the adapter's "fetch" and every status kept; with the optional operation "spec rollup", take the counts from it. If the adapter gives no way to list them, ask the user for the ticket refs. Then:

- **No tickets** → `/anvil:decompose`.
- **A non-empty frontier** (a `kind: agent` ticket that is not done and whose blockers are all satisfied, as `/anvil:implement` step 3 defines it) → `/anvil:implement`.
- **Every ticket done** → `/anvil:pr`, then `/anvil:retro`.
- **Otherwise** (open tickets but an empty frontier: human tickets, open asks, unmet blockers) → say what each open ticket waits on; suggest no skill.

With no spec named, show the flow below and ask which situation the user is in.

## 3. Anvil's main flow

The route most work travels. Where a Anvil skill replaces a stock one, use the Anvil one.

1. **`/anvil:setup-project`**, once per project (replaces `setup-matt-pocock-skills`).
2. **`/anvil:boot`**, when the work spans several repos: loads each repo's glossary and ADR folder.
3. **`/anvil:grill`** sharpens the idea by interview (replaces `grill-with-docs`). Detour: if a question needs a runnable answer, `/anvil:prototype`, then back to the grill.
4. **`/anvil:specify`** turns the thread into a spec (replaces `to-spec`).
5. **`/anvil:decompose`** splits the spec into one-repo tickets with typed blocking edges (replaces `to-tickets`).
6. **`/anvil:implement`** builds a ticket, or the whole spec in spec mode (replaces `implement` and `implement-spec`).
7. **`/anvil:standards-review`** reviews a change against the per-language standards files; stock `code-review` still runs inside `implement`.
8. **`/anvil:pr`** opens the draft PRs (replaces Pocock's `pr`).
9. **`/anvil:retro`** looks back over the spec and ranks improvements to the agent's environment. It is user-only: suggest it, never start it for the user. The stock `retro` stays the tool for one session.

## 4. On-ramps that route differently

- **A huge, foggy effort** → `/anvil:shape` charts the map; when it clears, go to `/anvil:specify`, not `to-spec`.
- **Bugs and requests piling up** → `/anvil:triage`; the agent-ready issues it produces go to `/anvil:implement`.
- **Something broken** → `/anvil:diagnosing-bugs`; the fix goes through `/anvil:implement`.
- **Explain how a ticket or spec's committed changes fit together** → `/anvil:walkthrough`. Optional, before or after shipping; not a review gate. `--export` asks where to save Markdown and, on request, offline HTML. A flow explanation describes the system at a revision; a walkthrough describes a change; `retro` improves the working environment.

## 5. Everything else

For the standalone skills, the vocabulary skills (`domain-modeling`, `codebase-design`) and the phase boundaries (continue, clear, handoff, subagent, compact), point the user at the upstream `ask-matt` skill in Matt Pocock's skills; it is not vendored, so it is not an `/anvil:` command. Do not copy its text here.
