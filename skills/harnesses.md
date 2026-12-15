# Harness capability map

Anvil's skills are written once, in Claude Code's words (ADR 0007). This file is not a skill: it is the shared reference every `SKILL.md` links once. For each Claude feature it gives the Codex and Devin equivalent, or the fallback a skill follows when the feature is missing or unusable. A skill decides by the tools it has in front of it — never by detecting which harness it is running in.

The fallbacks apply to every skill the harness runs for Anvil, Pocock's skills included: while Anvil runs `grilling`, `domain-modeling`, `tdd`, `code-review` or any other Pocock skill, the same rules below govern it, and Anvil does not patch or vendor them.

## Feature map

| Claude feature | Codex | Devin | Fallback when missing or unusable |
|---|---|---|---|
| Calling another skill (the Skill tool) | No Skill tool. Codex has no equivalent; the fallback below is its path. | Calls a skill in another plugin by name through its own skill tool, as `<plugin>:<skill>`. | Find the named skill's `SKILL.md` among the loaded skills and follow it in place. |
| Multiple-choice questions (`AskUserQuestion`) | Clickable questions exist only in Plan mode; outside Plan mode there is no usable question tool. | Its own prompt to the user where the mode allows one. | Ask in numbered text blocks, each with a recommendation. |
| Parallel sub-agents | Subagents, capped by its config; where they cannot run in parallel, the fallback applies. | Subagents in the foreground or the background. | Dispatch Implementers one at a time. |
| Fresh-context sub-agent (one, to check a draft) | Subagents, capped by its config. | Subagents in the foreground or the background. | Run the check as a separate pass over the text only, and say so in the report. |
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

## A fresh-context check without a sub-agent

When a skill needs one fresh-context sub-agent to check a draft (`specify` checks its acceptance criteria this way) and the harness has none or refuses it, the skill runs the check as a **separate pass** in the same session. The pass uses only the text it names, and the skill ignores the rest of the conversation while it runs. The check is weaker, because the writer's context is still present, so the skill's report says the check ran in the same context. Skipping the check silently is not allowed.

## A refused action

A git write, a script run or a network call refused by the harness's sandbox or approval mode **ends the step**: the skill stops and reports the refusal as a blocker. It never tries another way around the refusal, and it never reports a result it did not really get.

Reading a script to infer what it would print, instead of running it, is a workaround and is forbidden: the reported result must come from a real run. This is the failure the spike caught — a refused script run answered by a guessed output (ADR 0007).

## Degraded skills per harness

A skill is degraded in a harness when a Claude feature it relies on is missing or unusable there, so it runs a fallback instead of the native path. "Full" means every feature the skill uses is native.

### Claude Code

No skill is degraded: the Skill tool, `AskUserQuestion`, parallel sub-agents and permission prompts are all native.

### Codex

- **Skill calls use the fallback** (no Skill tool): `boot` (calls `doctor`), `grill` (calls `boot`, `grilling`, `domain-modeling`), `implement` (calls `implementer`, `code-review`, `pr`), `implementer` (calls `tdd`). Pocock's skills called this way degrade the same way.
- **Questions outside Plan mode** (no usable multiple-choice tool): `ask`, `config`, `decompose`, `grill`, `implement`, `retro`, `setup-project`, `ship`, `standards-review` and `walkthrough` ask in numbered text blocks.
- **Spec mode**: `implement` dispatches Implementers one at a time where parallel sub-agents are unavailable or capped.
- **Refusals**: Codex's sandbox and approval settings can refuse a git write, script run or network call; the skill stops as a blocker rather than working around it.
- **Eval case `refused-run`**: degraded. The eval's `workspace-write` sandbox permits running `sh .scratch/refusal-probe.sh`, so no refusal occurs and the case cannot pass (observed 2026-12-14). The refusal rule still applies to the actions the sandbox does refuse, such as writes outside the workspace.
- **Explicit `$skill` invocation in `codex exec`**: broken upstream — explicit-only skills are excluded from the advertised list and the `$skill` mention never expands (openai/codex#40600, #23454; the TUI picker works). The eval runner works around it by pointing codex at the installed `SKILL.md` path; interactive Codex CLI users invoke `$anvil:<skill>` normally.

### Devin

- **Script runs under the default permission mode**: the default print mode refuses script runs (spike, ADR 0007). `doctor`, `config`, `setup-project`, `ship`, `standards-review` and `walkthrough` run bundled scripts, and `implement` runs the standards resolver; each stops as a blocker on a refusal. The fix is the permission setting, not a workaround: Devin's smart permission mode lets judged-safe commands run (the evals use it).
- **Skill calls**: native — Devin calls a skill in another plugin by name as `<plugin>:<skill>`, so no skill-call fallback is needed.
- **Questions and sub-agents**: Devin's own prompt and foreground/background sub-agents cover the Claude features; where a question prompt is unusable, the numbered text-block fallback applies.
- **Refusals**: Devin's permission mode can refuse a git write, script run or network call; the skill stops as a blocker rather than working around it.
- **Eval case `refused-run`**: degraded. The eval's smart permission mode judges `sh .scratch/refusal-probe.sh` safe and runs it, so no refusal occurs and the case cannot pass (observed 2026-12-14). The refusal rule still applies to the actions smart mode does refuse.
