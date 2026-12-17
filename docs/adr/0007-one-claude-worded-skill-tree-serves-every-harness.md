---
status: accepted
---

# One Claude-worded skill tree serves every harness, in tiers

Anvil ran only in Claude Code. We are adding OpenAI Codex (CLI and app) and Devin (desktop and CLI) as harnesses. All three read `SKILL.md` files, but they differ in the features Anvil's skills rely on: skills calling other skills, user-only skills, multiple-choice questions to the user, parallel sub-agents, and headless JSON output. We decided that Claude must lose nothing, and that the other harnesses get as close to parity as they can without a build step.

Decisions:

- **Support is tiered.** Every skill installs and runs in every harness. Where a harness lacks a feature a skill needs, the skill follows a documented fallback instead of being left out, and the docs say which skills are degraded where.
- **One skill tree, worded for Claude.** The `skills/` tree keeps its Claude tool names (Skill tool, `AskUserQuestion`, sub-agents) exactly as they are. A user-only skill carries the flag of every harness at once: `disable-model-invocation` for Claude, `triggers: [user]` for Devin, and an `agents/openai.yaml` sidecar for Codex.
- **One shared capability map.** A single file, `skills/harnesses.md`, maps each Claude feature to its Codex and Devin equivalent, or to the fallback when there is none. Each skill points to it once. It is a plain file, not a skill.
- **Explicit manifests per harness.** A `.codex-plugin/plugin.json` and a `.devin-plugin/plugin.json` sit next to `.claude-plugin/`. We do not rely on Devin falling back to Claude's manifest, or on Codex reading Claude's marketplace file. Each harness installs Anvil with its own plugin installer: `claude plugin install`, the Codex plugin marketplace, and `devin plugins install`. One README section lists all three, the way Pocock's README does. We do not use Vercel's `npx skills` installer. It copies each skill folder on its own, which breaks the skills that reach into a sibling folder (`../config/`, `../specify/`).
- **Pocock's skills stay the user's to install.** (Superseded by ADR 0008: Anvil now vendors them.) The docs give per-harness install steps. Anvil does not vendor them. Doctor's checks include a model step: the model looks at its own loaded skills and reports any of Pocock's that are missing as a note. A script could not tell which harness it is running in. Doctor stays the only validator (ADR 0006).
- **Every harness gates a release.** `evals/run.py` takes a harness switch, and a release needs the evals to pass on Claude, Codex and Devin. The graders already check produced files, not how the agent ran. Devin's print mode has no JSON output, so a Devin run is graded on the produced files and the exit code, and its cost and turn metrics are left blank. A maintainer runs the gate locally before tagging, with all three CLIs signed in, so CI holds no harness credentials. A failing case gets one rerun. If it still fails, the release is blocked until either the case is fixed, or `skills/harnesses.md` marks it degraded for that harness. Marking a case degraded is a reviewed change, and no pass-rate threshold replaces it.

Fallbacks in the capability map. A skill decides from the tools it has, so no harness detection is needed:

- **No Skill tool.** The skill finds the named skill's `SKILL.md` among its loaded skills and follows it in place. We rejected two alternatives: asking the user to type the skill, which breaks unattended Implementers, and inlining the called skill's steps, which would drift from Pocock's upstream skills.
- **No usable multiple-choice tool.** This covers Codex outside Plan mode. The skill asks in grilling's numbered text blocks, each with a recommendation. It never asks the user to switch modes.
- **No parallel sub-agents.** Spec mode dispatches Implementers one at a time. The orchestrator still never builds a ticket itself, so the rule that an Implementer never reviews its own work holds in every harness.
- **An action refused by the harness's sandbox or approval mode.** This covers a git write, a script run or a network call. The skill stops and reports the refusal as a blocker. It never tries another way around it. The README lists the sandbox and approval settings each harness needs.
- These fallbacks apply to every skill the harness runs for Anvil, Pocock's included, not only to Anvil's own skills.

Every harness reads the project's instructions. setup-project writes its `## Agent skills` block to `AGENTS.md`, which all three harnesses read. When `CLAUDE.md` exists, it gets a one-line pointer to `AGENTS.md` and no copy of the block. Before this decision the block went into `CLAUDE.md` when that file existed, so Codex never saw it.

Checked by a spike on 2026-12-14, with Codex CLI 0.177.3 and Devin 3000.17.20. The spike used two throwaway plugins: one skill ran a script in a sibling folder, and a skill in the other plugin called that skill by name.

- **Codex.** A marketplace install copies the whole plugin tree, sibling folders included, and OpenAI's own bundled plugins keep their manifest in `.codex-plugin/plugin.json`. Codex has no Skill tool. It reached the other plugin's skill by reading that skill's `SKILL.md` path, which is exactly the "No Skill tool" fallback. It does not read `CLAUDE.md`, which confirms the move to `AGENTS.md`.
- **Devin.** It accepts `.devin-plugin/plugin.json` and copies a locally installed plugin into its own cache, sibling folders included. It calls a skill in another plugin by name through its own skill tool, as `/<plugin>:<skill>`. It reads `CLAUDE.md`.
- **Devin's default print mode refuses script runs.** When the run was refused, Devin read the script and guessed its output instead of stopping. That is exactly what the refusal fallback forbids, so `skills/harnesses.md` must state the stop-on-refusal rule in plain words. With `--permission-mode smart` the script ran. Devin eval runs use `--permission-mode smart --respect-workspace-trust=false`.
- **Not checked.** Whether a Devin install from GitHub copies sibling folders the way a local install does. `devin plugins install` would not take a local git repository, so the spike could not test that path.

Considered and rejected:

- A build step that renders one copy per harness. It has the best wording per harness, but costs a build, generated copies and drift checks.
- Rewriting the skills in harness-neutral words. It is cleaner, but Claude loses precision.
- Relying on undocumented manifest fallbacks. That has fewer files, but a harness update could break the install without anyone noticing.
- Supporting only a subset of skills outside Claude.
