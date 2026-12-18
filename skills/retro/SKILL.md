---
name: retro
description: "Retrospective on one spec across all its repos and sessions: ranks improvements to the agent's environment under the categories of the per-session `retro` from Pocock's skills plus Spec and decomposition, using the tracker's event history when it has one. Writes nothing unless asked. Use after a spec ships, or when the user asks for a retro of a spec."
disable-model-invocation: true
triggers: [user]
---

# Retro

When a Claude feature this skill names is missing or unusable in your harness — no Skill tool, no multiple-choice tool, no parallel sub-agents, or a refused action — follow the fallback in [the capability map](../harnesses.md) (ADR 0007).

Look back over one spec and rank improvements to the coding agent's **environment** (not the code), so the next spec starts better. The per-session `retro` from Pocock's skills stays the tool for one session.

Adapted from mattpocock/skills (`retro`), MIT License.

## Read first

- `docs/agents/layout.md` (repos and paths) and `docs/agents/issue-tracker.md`. If one is missing, tell the user to run `/anvil:setup-project` and stop.
- The spec the user names. With no argument, ask which spec. The retro never guesses one.

## Rules

- Read-only. Write nothing to the tracker or any repo (no comment, label, ticket or file) unless the user asks after step 5.
- Use the optional operations "spec rollup" and "event history" only as `skills/setup-project/trackers/README.md` ("Optional operations") says. Without them, step 2 takes the fallback path with no error.

## 1. Collect the spec's tickets

Expand the spec to its tickets as `/anvil:pr` step 1 does (through the adapter's `fetch`), keeping every status, and note each ticket's `repo`. With the optional operation "spec rollup", take the totals from it.

## 2. Gather the evidence

**With "event history"**: run it for each ticket and map each event to the category it points at; the adapter's entry says which of its verbs are request-changes, takeover, stale lease and reopen. A per-event count is the evidence; read the ticket's comments (the adapter's "fetch") only for the reason behind an event.

| Event | Category |
|---|---|
| request-changes verdict, or more than one submit | Coding standards, and Automated checks when a check could have caught it |
| ask (and its answer) | Spec and decomposition |
| takeover, stale lease, or a ticket released and claimed again | Tool economy |
| reopen after done | Automated checks |
| ask unanswered for more than a day (`at` of `ask` to `answer`, or still open), or a blocker or waiting-on link in the ticket's checkpoint or links | Information access |

**Without it** (the tracker has no event history, or the operation failed): read each ticket's comments and status through the adapter's "fetch" and map what they say to the same categories (a reviewer asking for changes, a question to the user, a ticket that changed hands, a reopened ticket, a stated blocker). Do not mention the missing history.

**Delegate the reading.** Run one sub-agent per repo (in parallel) to read the ticket evidence and the session logs and return a summary of candidates with their sources; raw comments and logs stay out of this context.

**Session logs, on every tracker**: events cannot show expensive tool calls or slow searches. Search the session logs on this machine for the spec's sessions (find them where the harness stores them, per repo path, without hard-coding a location; match on the spec reference, ticket references and branch names) and read them for Navigation, Tool economy, No-ops and Information access candidates. If none are found, say so and go on.

## 3. Find the candidates

Group the evidence under the categories of the per-session `retro` from Pocock's skills (Navigation, Automated checks, Coding standards, Global AGENTS.md, Tool economy, No-ops, Information access) plus **Spec and decomposition**: where the spec or the breakdown caused rework, questions or blocked tickets (a vague acceptance criterion, a missing edge, a ticket too large for one context). Apply that upstream `retro`'s guidance for each category, including its mechanical-versus-judgement rule for coding standards. A candidate names the category, the tickets and repos it came from, the events or log lines that show it, and one suggested change to the environment.

## 4. Rank

Order the candidates by how many tickets they touched, then how many events or log lines support them, then the cheaper fix first; break ties by category, in the order of step 3. Give each its reason for ranking where it does.

## 5. Present, then stop

Show the ranked list, the evidence source (event history, comments, session logs) and the tickets read. Then ask which, if any, the user wants filed or written; file or write only those, through the adapter's `create child` for tickets. File nothing otherwise.
