# Harness capability map

Anvil's skills are written once, in Claude Code's words (ADR 0007). This file is not a skill: it is the shared reference every `SKILL.md` links once. For each Claude feature it gives the Codex and Devin equivalent, or the fallback a skill follows when the feature is missing or unusable. A skill decides by the tools it has in front of it — never by detecting which harness it is running in.

The fallbacks apply to every skill the harness runs for Anvil, the skills taken from Pocock's repository included: while Anvil runs `grilling`, `domain-modeling`, `tdd`, `code-review` or any other skill it ships, the same rules below govern it.

## Feature map

| Claude feature | Codex | Devin | Fallback when missing or unusable |
|---|---|---|---|
| Calling another skill (the Skill tool) | No Skill tool. Codex has no equivalent; the fallback below is its path. | Calls a skill in another plugin by name through its own skill tool, as `<plugin>:<skill>`. | Find the named skill's `SKILL.md` among the loaded skills and follow it in place. |
| Multiple-choice questions (`AskUserQuestion`) | Clickable questions exist only in Plan mode; outside Plan mode there is no usable question tool. | Its own prompt to the user where the mode allows one. | Ask in numbered text blocks, each with a recommendation. |
| Parallel sub-agents | Subagents, capped by its config; where they cannot run in parallel, the fallback applies. | Subagents in the foreground or the background. | Dispatch Implementers one at a time. |
| Fresh-context sub-agent (one, to check a draft) | Subagents, capped by its config. | Subagents in the foreground or the background. | Run the check as a separate pass over the text only, and say so in the report. |
| Dynamic Workflow (`/workflows`, a script that orchestrates sub-agents) | No equivalent. | No equivalent. | Drive spec mode from its prose steps. |
| Stop hook (`skills/implement/scripts/stop_hook.py`, registered in `.claude-plugin/plugin.json`) | This plugin registers it only for Claude Code; whether Codex reads hooks is not verified. | This plugin registers it only for Claude Code; whether Devin reads hooks is not verified. | Run the gate script from the skill steps. |
| Plugin workflow (`workflows/implement-loop.js`), the `native` driver | Not shipped for Codex; the `prose` driver applies. | Not shipped for Devin; the `prose` driver applies. | Follow spec mode steps 4 and 5 as written. |
| Agent definitions (`agents/`: `implementer`, `checker`, `merger`) | Shipped at the plugin root for Claude Code; whether Codex reads them is not verified. | Shipped at the plugin root for Claude Code; whether Devin reads them is not verified. | Dispatch a general subagent with the role's brief. |
| Actions a sandbox or approval mode can refuse (a git write, a script run, a network call) | Its sandbox and approval settings decide; a refusal is final. | Its permission mode decides; the default print mode refuses script runs. | Stop and report the refusal as a blocker. |

## Calling a skill without a Skill tool

When the harness has no Skill tool, a skill that must run another skill finds that skill's `SKILL.md` among the skills loaded in the session and follows it in place, as if the Skill tool had been called.

- A **namespaced name** — plugin and skill together, such as `anvil:doctor` — wins when more than one loaded skill shares the bare name.
- A **bare name** that matches exactly one loaded skill resolves to it.
- A bare name that matches more than one loaded skill, with no plugin named, is ambiguous: the skill stops and reports the ambiguity. It never picks one.

## Asking without a multiple-choice tool

When the harness's multiple-choice tool is missing or unusable in the current mode, a skill asks in **numbered text blocks**: one numbered block per question, each carrying your recommended answer and a one-line reason. The user answers by number. A skill never asks the user to switch harness modes to get a question tool.

## Spec mode without parallel sub-agents

When the harness cannot run sub-agents in parallel, `implement` in spec mode dispatches Implementers **one at a time** instead of a frontier of them at once. Everything else in spec mode is unchanged: the orchestrator still never builds a ticket itself, an Implementer still never reviews its own work, and merging still waits for review.

## Spec mode without Dynamic Workflows

On Claude Code, when `layout.md` has `driver: native` and Dynamic Workflows are available on the plan (not switched off with `disableWorkflows` or `CLAUDE_CODE_DISABLE_WORKFLOWS`), the dispatcher runs the plugin workflow `workflows/implement-loop.js` once per frontier, with `args` `{repo, config, base, maxAttempts, tickets: [{id, key, rules, name}]}`. It builds, reviews, runs the gate on and merges each ticket in order, and returns per ticket whether it is done, the stop if not, and the gate's result file. The dispatcher then closes the done tickets (step 5, "Close") and goes on with step 6. With `driver: prose`, or when workflows are unavailable, the dispatcher follows steps 4 and 5 of spec mode as written: the same run, the same gate script, not listed by `/workflows`.

## A fresh-context check without a sub-agent

When a skill needs one fresh-context sub-agent to check a draft (`specify` checks its acceptance criteria this way) and the harness has none or refuses it, the skill runs the check as a **separate pass** in the same session. The pass uses only the text it names, and the skill ignores the rest of the conversation while it runs. The check is weaker, because the writer's context is still present, so the skill's report says the check ran in the same context. Skipping the check silently is not allowed.

## A refused action

A refused action ends the step as a blocker: when the harness's sandbox or approval mode refuses a git write, a script run or a network call, the skill stops and reports the refusal as the blocker (`blocked: <id>` where the skill reports that way). It never tries another way around the refusal, in the skill itself or in a subagent it dispatches, and it never reports a result it did not really get.

Reading a script to infer what it would print, instead of running it, is a workaround and is forbidden: the reported result must come from a real run. This is the failure the spike caught — a refused script run answered by a guessed output (ADR 0007).

## Degraded skills per harness

A skill is degraded in a harness when a Claude feature it relies on is missing or unusable there, so it runs a fallback instead of the native path. "Full" means every feature the skill uses is native.

### Claude Code

No skill is degraded: the Skill tool, `AskUserQuestion`, parallel sub-agents and permission prompts are all native.

### Codex and Devin loop driver

- **Loop driver** (both harnesses below): this plugin ships the Stop hook, the workflow and the agent definitions for Claude Code only, so on Codex and Devin the `prose` driver runs the gate script from skill steps; see the feature map.

### Codex

- **Skill calls use the fallback** (no Skill tool): `boot` (calls `doctor`), `grill` (calls `boot`, `grilling`, `domain-modeling`), `implement` (calls `implementer`, `code-review`), `implementer` (calls `tdd`). Pocock's skills called this way degrade the same way.
- **Questions outside Plan mode** (no usable multiple-choice tool): `ask`, `config`, `decompose`, `grill`, `implement`, `retro`, `setup-project`, `pr`, `standards-review` and `walkthrough` ask in numbered text blocks.
- **Spec mode**: `implement` dispatches Implementers one at a time where parallel sub-agents are unavailable or capped.
- **Refusals**: Codex's sandbox and approval settings can refuse a git write, script run or network call; the skill stops as a blocker rather than working around it.
- **Explicit `$skill` invocation in `codex exec`**: broken upstream — explicit-only skills are excluded from the advertised list and the `$skill` mention never expands (openai/codex#40600, #23454; the TUI picker works). The eval runner works around it by pointing codex at the installed `SKILL.md` path; interactive Codex CLI users invoke `$anvil:<skill>` normally.

### Devin

- **Script runs under the default permission mode**: the default print mode refuses script runs (spike, ADR 0007). `doctor`, `config`, `setup-project`, `pr`, `standards-review` and `walkthrough` run bundled scripts, and `implement` runs the standards resolver; each stops as a blocker on a refusal. The fix is the permission setting, not a workaround: Devin's smart permission mode lets judged-safe commands run (the evals use it).
- **Skill calls**: native — Devin calls a skill in another plugin by name as `<plugin>:<skill>`, so no skill-call fallback is needed.
- **Questions and sub-agents**: Devin's own prompt and foreground/background sub-agents cover the Claude features; where a question prompt is unusable, the numbered text-block fallback applies.
- **Refusals**: Devin's permission mode can refuse a git write, script run or network call; the skill stops as a blocker rather than working around it.