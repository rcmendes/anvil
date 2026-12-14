---
title: Support Codex and Devin as harnesses
status: ready
key: ISSUES-95
type: epic
priority: medium
links:
- type: adr
  target:
    system: file
    id: anvil/docs/adr/0007-one-claude-worded-skill-tree-serves-every-harness.md
repository: anvil
reporter: rodrigomendes
source_key: anvil:multi-harness:spec
created_at: 2026-12-14T21:42:30.908371Z
updated_at: 2026-12-14T21:42:34.990849Z
---

## Problem Statement

Anvil runs only in Claude Code. A developer whose team works in OpenAI Codex (CLI or app) or in Devin (Desktop or CLI) cannot install it. If they copy the skills by hand, the skills break in quiet ways. A user-only skill is started by the model on its own. A skill that calls another skill finds no Skill tool. The orchestration in spec mode assumes parallel sub-agents. When a harness's approval mode refuses a command, the agent may work around the refusal instead of stopping: in a spike, Devin guessed a script's output rather than running it. Codex also never reads `CLAUDE.md`, so the instructions setup-project writes there are invisible to it.

## Solution

Anvil installs in each of the three harnesses with that harness's own plugin installer. Every skill runs in every harness. Claude Code users see no change. Where Codex or Devin lacks a feature a skill relies on, the skill follows a documented fallback from one shared capability map, and the docs say which skills are degraded where. setup-project writes its instructions where every harness reads them. A release ships only after the evals pass on all three harnesses.

## User Stories

### US-01 Install Anvil in Codex

**As a** **Codex user**, **I want** to install Anvil from its Codex plugin marketplace, **so that** its skills load in both the Codex CLI and the Codex app.

### US-02 Install Anvil in Devin

**As a** **Devin user**, **I want** to install Anvil with Devin's plugin installer, **so that** its skills load in both Devin Desktop and the Devin CLI, under the same `anvil:` names as in Claude Code.

### US-03 Claude Code behaviour unchanged

**As a** **Claude Code user**, **I want** Anvil's install and every skill to behave exactly as before, **so that** supporting other *harnesses* costs me nothing.

The Claude wording of every skill stays as it is. Other *harnesses* get their behaviour from additions alone.

### US-04 One install section for every harness

**As an** **Anvil user**, **I want** one README section that gives the install steps for Anvil and for Pocock's skills in each *harness*, **so that** I can set up whichever *harness* I use without searching.

### US-05 Sandbox and approval settings per harness

**As an** **Anvil user**, **I want** the README to list the sandbox and approval settings each *harness* needs for Anvil's skills to run git, scripts and the network, **so that** an *Implementer* is not refused halfway through a ticket.

### US-06 User-only skills stay user-only in Codex

**As a** **Codex user**, **I want** every user-only skill to start only when I name it, **so that** Codex never starts setup, implementation or shipping on its own.

### US-07 User-only skills stay user-only in Devin

**As a** **Devin user**, **I want** every user-only skill to start only when I name it, **so that** Devin never starts setup, implementation or shipping on its own.

### US-08 Calling a skill without a Skill tool

**As an** **Anvil user** in a *harness* with no Skill tool, **I want** a skill that calls another skill to find that skill's instructions among the loaded skills and follow them in place, **so that** chains such as boot calling doctor still run.

When two loaded skills share the name, the one from the plugin the caller names wins. With no plugin named and more than one match, the skill stops and reports the ambiguity instead of picking one.

### US-09 Questions without a multiple-choice tool

**As an** **Anvil user** in a *harness* whose multiple-choice tool is missing or unusable in the current mode, **I want** a skill to ask in numbered text blocks, each with a recommendation, **so that** I can still answer every question, and I'm never asked to switch modes.

### US-10 Spec mode without parallel sub-agents

**As an** **Anvil user** running *spec mode* in a *harness* without parallel sub-agents, **I want** *Implementers* dispatched one at a time, **so that** the *spec* still gets built, and the orchestrator still never builds a ticket itself.

### US-11 Refused actions stop the skill

**As an** **Anvil user**, **I want** a skill to stop and report a blocker when the *harness* refuses a git write, a script run or a network call, **so that** no skill replaces a real result with a guessed one.

Reading a script and reporting what it would print counts as working around the refusal, and is forbidden.

### US-12 Fallbacks cover Pocock's skills

**As an** **Anvil user**, **I want** the fallbacks to apply to Pocock's skills while Anvil runs them, **so that** grilling, tdd, domain-modeling and code-review degrade the same way as Anvil's own skills.

### US-13 See which skills are degraded

**As an** **Anvil user**, **I want** the capability map to list each skill that is degraded in each *harness*, and how, **so that** I know what to expect before I start.

### US-14 Agent skills block goes to AGENTS.md

**As an** **Anvil user**, **I want** setup-project to write its Agent skills block to AGENTS.md, **so that** every *harness* reads the project's instructions.

### US-15 CLAUDE.md points to AGENTS.md

**As a** **Claude Code user** whose project has a CLAUDE.md, **I want** setup-project to add a one-line pointer to AGENTS.md instead of a copy of the block, **so that** the instructions exist once and Claude Code still finds them.

A re-run of setup-project on a project whose block sits in CLAUDE.md moves the block to AGENTS.md and leaves the pointer. A second re-run changes nothing.

### US-16 Doctor reports missing Pocock skills

**As an** **Anvil user**, **I want** doctor to report each of Pocock's skills that my *harness* has not loaded, as a note, **so that** I find a missing install before a skill fails halfway.

### US-17 Run the evals on one harness

**As a** **maintainer**, **I want** to choose the *harness* the evals run on, **so that** I can check Anvil's skills in Claude Code, Codex or Devin from one command.

The run installs the current checkout into that *harness* and removes it afterwards, even when a case fails.

### US-18 Grade Devin runs without JSON output

**As a** **maintainer**, **I want** a Devin eval run graded on the files it produces and its exit code, **so that** Devin can gate a release although its print mode has no JSON output.

A Devin run uses the narrowest permission mode that lets scripts run (smart), never the mode that approves everything. Its cost and turn metrics stay blank.

### US-19 Release gate across harnesses

**As a** **maintainer**, **I want** a release to need every eval case to pass on all three *harnesses*, with one rerun for a failing case, **so that** no *harness* regresses without anyone noticing.

A case that still fails blocks the release, until either it is fixed or the capability map marks it degraded for that *harness* in a reviewed change. There is no pass-rate threshold.

### US-20 Manifests stay in step

**As a** **maintainer**, **I want** the *verify command* to fail when the three plugin manifests differ in name, version or description, **so that** no *harness* ships a stale version.

### US-21 Every skill carries its harness flags

**As a** **maintainer**, **I want** the *verify command* to fail when a user-only skill lacks any of its three *harness* flags, or when a skill does not link the capability map, **so that** a missing flag never ships silently.

### US-22 Eval setup-project's instruction files

**As a** **maintainer**, **I want** an eval case that runs setup-project on a fixture with a CLAUDE.md, and checks that the block landed in AGENTS.md and the pointer in CLAUDE.md, **so that** the instruction-file behaviour is proven in each *harness*.

## Implementation Decisions

- Single repo (anvil). There is no build step, and one skill tree serves every harness (ADR 0007).
- **Plugin manifests.** Add a Codex manifest in the `.codex-plugin` folder, the layout OpenAI's own bundled plugins use, and a Devin manifest in the `.devin-plugin` folder, next to the existing Claude manifest. Add a Codex marketplace file so Codex users can add the repo as a marketplace. Name, version and description match across all three.
- **User-only flags.** Each user-only skill carries three flags: Claude's `disable-model-invocation`, Devin's `triggers: [user]` in the same frontmatter, and a Codex sidecar (`agents/openai.yaml`) that turns implicit invocation off. Model-invocable skills (boot, doctor, implementer) carry none of the three, because ADR 0004 requires that other skills can call them.
- **Capability map.** A new plain Markdown file sits at the root of the skills tree, beside the skill folders, and is not itself a skill. For each Claude feature it gives the Codex and Devin equivalent, or the fallback (US-08 to US-12). It also lists the degraded skills per harness (US-13). Each skill links it once, with a relative link. A skill decides by the tools it has, never by detecting which harness it is in.
- **Refusal rule.** The capability map states in plain words that a refused action ends the step as a blocker, and that reading a script to infer its output is a workaround. The Implementer and implement carry the same rule.
- **setup-project.** Its Agent skills block moves from "CLAUDE.md if it exists, else AGENTS.md" to "always AGENTS.md, plus a one-line pointer in CLAUDE.md when that file exists". A re-run migrates an existing block and is idempotent.
- **doctor.** Its SKILL.md gains a model step after the script: list Pocock's four skills that the harness has not loaded, as notes. The script does not change, and doctor stays the only validator (ADR 0006).
- **Eval runner.** It gains a harness option (claude, codex, devin; claude by default), and the case prompts and graders are shared. Each harness has its own way to install and remove the checkout (Claude's plugin-dir flag; a local Codex marketplace; a local Devin plugin install), its own invocation (Claude and Devin take `/anvil:<skill>`, Codex takes `$<skill>`), and its own result reader (Claude and Codex JSON; Devin exit code only). Devin runs with the smart permission mode and workspace trust off, inside the eval's temp directory.
- **New eval case.** A setup-project case runs on a fixture that has a CLAUDE.md, and grades the two files on disk.
- **README.** One install section with three harness blocks (Anvil, then Pocock's skills), the sandbox and approval settings per harness, and a link to the capability map's list of degraded skills.

## Testing Decisions

- A good test checks behaviour from the outside, through files on disk and a skill's final report, never through a skill's wording. The one exception is the structural tests, whose whole job is to catch a missing flag or link.
- **Seam 1, the eval run per harness (primary).** It runs real skills headless in each harness on the fixture workspace, and grades the files they produce. It catches broken installs, unreachable sibling scripts, skill-to-skill calls that fail, user-only skills started by the model, and the instruction-file behaviour (through the new setup-project case). It misses interactive behaviour: questions are pre-answered in the prompt, so the text-block fallback is checked only by reading the run's final message. It costs model calls, so it runs before a release, not on every verify.
- **Seam 2, the structural tests in the verify suite.** They cover manifests in step, the three flags on each user-only skill, no flags on model-invocable skills, the capability-map link in each skill, and setup-project naming AGENTS.md. They catch omissions on every commit. They miss everything about runtime behaviour.
- Prior art: the existing skill-structure tests (frontmatter, bundled references, and the plugin manifest), the flow-contract tests (invocability matching ADR 0004), and the eval runner with its graders and fixture.

## Threat Model

- **Assets:** the user's repository and its git history, the user's machine and the home folders of their harness, and the accounts of each harness.
- **Trust boundaries:** the plugin source the user installs from (GitHub), each harness's sandbox and approval mode, and other plugins loaded beside Anvil.
- **Abuse case: a skill shadows another by name.** A same-named skill from another plugin could be followed through the no-Skill-tool fallback. Mitigation: the fallback resolves a namespaced name (plugin and skill) and stops when a bare name is ambiguous (US-08).
- **Abuse case: working around a refused command.** An agent works around a sandbox refusal and reports a guessed result as real. Mitigation: the refusal rule (US-11), stated in the capability map and in implement and the Implementer, and tested through the Devin eval.
- **Abuse case: user-only skill started by the model.** The model starts a user-only skill unprompted, for example ship or implement in Codex. Mitigation: three flags per user-only skill (US-06, US-07), enforced by a structural test (US-21) and exercised by the evals.
- **Abuse case: evals widening the maintainer's permissions.** Mitigation: Devin's runs use smart, never the mode that approves everything, only inside the eval's temp directory. Codex keeps its default sandbox. The runner removes the plugins it installs, even when a case fails (US-17).
- **Out of reach:** a malicious Anvil release itself. Users trust the repo they install, as with any plugin, and no harness signs plugins.

## Non-functional Requirements

- **Compatibility:** Claude Code behaviour is unchanged (US-03). Tested floors: Codex CLI 0.177.3 and Devin 3000.17.20 (spike, 2026-12-14). There are no new runtime dependencies; Python 3.9+ and git stay the only ones.
- **Idempotency:** a re-run of setup-project never duplicates the block or the pointer. An eval re-run on a harness leaves no installed plugin or marketplace behind.
- **Migration and rollback:** existing projects move their Agent skills block to AGENTS.md on the next setup-project run. Rolling back is reinstalling the previous plugin version, and a CLAUDE.md that keeps its pointer still works.
- **Observability:** the eval output names the harness, each case's pass or fail with reasons, and the rerun. Devin's cost is reported as unknown, not as zero.
- **Performance:** no change for users. The release gate runs the eval suite three times, by hand.
- **Data retention and privacy:** evals use a temp machine config and temp folders, and never read or write the maintainer's real Anvil machine config. No harness credentials go into CI.
- **Availability and consistency:** None, because Anvil is a set of local skill files with no service.

## Acceptance Criteria

- [ ] On a clean machine, following the README installs Anvil in Codex, and the Codex CLI lists Anvil's skills.
- [ ] Following the README installs Anvil in Devin, and `devin plugins info anvil` lists every skill under `/anvil:`.
- [ ] Every Anvil skill directory with a SKILL.md is present in each harness's installed copy of the plugin, together with its sibling folders.
- [ ] The Claude Code eval cases pass with the same results as before this change.
- [ ] Each user-only skill has all three flags, and no model-invocable skill has any; a structural test fails when one is missing.
- [ ] The three manifests have equal name, version and description; a structural test fails when they differ.
- [ ] Every skill links the capability map once; a structural test fails when one does not.
- [ ] The capability map has an entry for each fallback: skill calls, multiple-choice questions, parallel sub-agents and refused actions. It also lists the degraded skills per harness, and says the fallbacks apply to Pocock's skills.
- [ ] In a Devin eval run where a script run is refused, the skill reports a blocker and does not report the script's output.
- [ ] On a fixture with a CLAUDE.md, setup-project writes the block to AGENTS.md, and CLAUDE.md gets one pointer line and no copy of the block. A second run changes neither file.
- [ ] With one of Pocock's skills not installed, doctor's report has a note naming it, and the exit status is unchanged.
- [ ] The eval runner accepts claude, codex and devin. After a run, including one with a failing case, no Anvil plugin or eval marketplace remains installed in Codex or Devin.
- [ ] Every eval case, the new setup-project case included, passes on all three harnesses, or the capability map marks the case degraded for that harness.
- [ ] The README has one install section with Claude Code, Codex and Devin blocks, Pocock's install steps for each, and the sandbox and approval settings for each.

## Out of Scope

- Harnesses other than Claude Code, Codex and Devin (such as Cursor, opencode, Copilot and Gemini CLI), and Vercel's `npx skills` installer.
- Vendoring or patching Pocock's skills.
- Running the release gate in CI, and holding harness credentials there.
- A build step that renders per-harness copies of the skills.
- Asking users to switch Codex into Plan mode to get clickable questions.
- Cost and turn metrics for Devin eval runs.

## Further Notes

- The decisions are in ADR 0007, together with the spike findings.
- Not verified: whether a Devin install from GitHub copies sibling folders the way a local install does. The first real Devin install from the repo checks this (acceptance criterion 3).
- Codex has no Skill tool, so it already follows the fallback in US-08, and its eval runs prove that path. Devin calls skills in other plugins by name, natively.
