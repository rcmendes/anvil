---
title: 'Bedrock as the workflow layer over Orbit: tracker contract, Orbit features, retro, ask and conversions'
status: done
key: ISSUES-60
resolution: completed
type: epic
priority: medium
repository: anvil
reporter: rodrigomendes
source_key: bedrock:bedrock-over-orbit:spec
created_at: 2026-12-11T18:36:59.233147Z
updated_at: 2026-12-12T02:34:57.213020Z
resolved_at: 2026-12-12T02:34:57.213020Z
---

## Problem Statement

Bedrock is the agent-workflow layer and Orbit is now only an issue tracker (Orbit's own epic ORBIT-227 removes its overlay skills and its built-in `mattpocock` profile). Several gaps follow from that split.

- In a Bedrock project, Bedrock's tracker file replaces the one Pocock's setup writes, but it lacks the four sections Pocock's stock skills look up. Stock `triage`, `to-tickets` and `wayfinder` find no instructions there.
- Orbit has features Bedrock never uses: atomic batch publishing, review evidence, spec rollups, critical-path and overlap-aware scheduling, per-issue checks, policy rules, external blockers, artifact links and delivery properties. Those features would make *spec mode* faster and safer.
- Bedrock has no retrospective scoped to a *spec*, and no router that tells a developer which Bedrock or stock skill fits their situation. Kinetic had both; kinetic is sunsetted and Bedrock is its successor.
- Seven of the owner's repos still run on the old setup: six Boards use the `mattpocock` profile's workflow (one of them, exatiq, is unreadable today because of it), and teramigo runs on kinetic's profile. Three repos carry Orbit's overlay skills. The kinetic plugin is still installed.

## Solution

- Bedrock's Orbit tracker file also answers the stock skills, so a Bedrock project serves Bedrock's skills and Pocock's from one file.
- Bedrock uses Orbit's features as optional operations, each used only when `orbit capabilities --json` lists it. Every other tracker keeps working as today.
- A new `/bedrock:retro` looks back over one *spec* across all its repos and sessions, using the tracker's event history when it has one.
- A new `/bedrock:ask` routes a developer to the right skill, with Bedrock's flow as the main flow.
- The README retires kinetic and maps its skills to Bedrock's.
- The seven repos are converted to Bedrock by hand, the kinetic plugin is uninstalled, and the kinetic repo gets a retirement notice.

## User Stories

### US-01 Orbit tracker file answers the stock skills
**As a** **developer** who keeps Pocock's stock skills installed in a Bedrock project on Orbit, **I want** the project's tracker file to contain the four sections the stock skills look up (Conventions, "publish to the issue tracker", "fetch the relevant ticket", Wayfinding operations), each mapped onto Bedrock's tracker operations, **so that** stock `triage`, `to-tickets` and `wayfinder` work next to Bedrock's skills.

Triage roles are labels, not statuses. The four section headings are verbatim, because the stock skills find them by heading.

### US-02 Setup refreshes an existing Orbit tracker file
**As a** **developer** whose project already ran `/bedrock:setup` with Orbit, **I want** a setup re-run to offer the four new sections as a diff, **so that** existing projects gain them without hand edits.

### US-03 Optional Orbit operations are gated by capabilities
**As a** **developer** on any tracker, **I want** every new Orbit operation used only when the Board reports the capability, **so that** GitHub, GitLab, Jira, Linear, local and older Orbit Boards behave exactly as today.

### US-04 Decompose publishes the breakdown in one batch
**As a** **developer**, **I want** `/bedrock:decompose` on Orbit to publish the *spec*'s tickets, their blocking edges and their labels as one all-or-nothing batch, showing me a dry-run result first and writing nothing until I approve, **so that** a failed publish never leaves half a breakdown on the Board.

Source keys stay as today, so re-running the same batch after a crash completes it without duplicates.

### US-05 Decompose records the paths each ticket touches
**As a** **developer**, **I want** each ticket published to Orbit to carry the paths it is expected to change, **so that** *spec mode* can keep overlapping tickets apart.

### US-06 Decompose records ticket-specific checks
**As a** **developer**, **I want** checks that prove one ticket is done, beyond the repo's *verify command*, stored in the ticket's Orbit verification field, **so that** the implementer runs them and reports their result.

### US-07 Spec mode orders the frontier by critical path
**As a** **developer** running *spec mode* on Orbit, **I want** the *frontier* dispatched so that tickets unblocking the longest dependency chain start first, **so that** the slowest chain never starts late.

### US-08 Spec mode never runs overlapping tickets at once
**As a** **developer** running *spec mode* on Orbit with *work tracking*, **I want** a claim refused while another held ticket touches the same paths, **so that** parallel tickets in one repo never edit the same files and conflict on the *integration branch*.

### US-09 Implementer submits review evidence
**As a** **developer** with *work tracking* on Orbit, **I want** each implementer to submit its evidence (the *verify command* and its exit code, the ticket's own checks, the commit and the files) before reporting, **so that** the review and the Board show what was proven.

### US-10 Spec mode closes tickets through review
**As a** **developer** with *work tracking* on Orbit, **I want** *spec mode* to record request-changes on a failed review (returning the ticket to its implementer) and an approval only after the merge into the *integration branch*, **so that** a ticket is closed, and its dependents unblocked, only once its work is merged.

### US-11 Spec mode status reports come from one rollup
**As a** **developer** running *spec mode* on Orbit, **I want** each status report built from the tracker's rollup of the *spec* (done, open, blocked, per-status counts), **so that** reports are cheap and never miscounted.

### US-12 Ship records delivery on tickets
**As a** **developer**, **I want** `/bedrock:ship` on Orbit to record each repo's branch and PR address on its tickets and on the *spec*, **so that** the Board shows where every piece of work was delivered.

### US-13 Grill and specify link their artifacts to the spec
**As a** **developer**, **I want** the ADRs, research notes and prototypes produced while grilling or specifying linked from the *spec* on Orbit, **so that** the decisions behind the *spec* are one hop away.

### US-14 Non-issue blockers use the external blocker field
**As a** **developer** on Orbit, **I want** a blocker that is not another issue (waiting on a vendor, a credential, a decision outside the Board) recorded in Orbit's external-blocker field instead of a deferral plus a comment, **so that** the reason stays on the issue and the issue stays out of `orbit ready` until it is cleared.

### US-15 Setup offers review policy rules
**As a** **developer** who accepted *work tracking* on Orbit, **I want** `/bedrock:setup` to offer, once and opt-in, Board policy rules (the reviewer differs from the author, evidence is required before approval, a cap on review attempts that escalates to a person), **so that** the Board itself refuses a broken review loop.

### US-16 Retro ranks environment improvements for one spec
**As a** **developer**, **I want** `/bedrock:retro` on a *spec* to rank improvements to the agent's environment under the stock retro's categories plus a Spec and decomposition category, **so that** the next *spec* starts from a better environment.

It looks across every repo and session of the *spec*. The stock `retro` stays the tool for a one-session retro.

### US-17 Retro reads the tracker's event history
**As a** **developer** on Orbit, **I want** the retro built from the *spec*'s rollup and each ticket's event history (review verdicts, asks and answers, takeovers, reopens, blockers), mapped to the category each event points at, **so that** findings rest on what happened rather than on reconstructed state.

Mapping: request-changes and repeated submits point at coding standards and automated checks; asks at Spec and decomposition; takeovers and stale leases at tool economy; reopens after done at automated checks; long or external blockers at information access.

### US-18 Retro falls back on trackers without history
**As a** **developer** on a tracker without event history, **I want** the retro to use issue comments plus session logs instead, without an error, **so that** it works on every tracker.

Session logs are a source on every tracker, for what events cannot show (expensive tool calls, slow searches).

### US-19 Retro files nothing on its own
**As a** **developer**, **I want** the retro to present its ranked list and write nothing unless I ask, **so that** I decide what becomes work.

### US-20 Ask shows Bedrock's main flow
**As a** **developer**, **I want** `/bedrock:ask` to show Bedrock's flow (setup, boot for several repos, grill, prototype detour, specify, decompose, implement, standards review, ship, retro) and say where a Bedrock skill replaces a stock one, **so that** I pick the right skill without remembering them all.

Replacements: setup for `setup-matt-pocock-skills`, grill for `grill-with-docs`, specify for `to-spec`, decompose for `to-tickets`, implement for `implement` and `implement-spec`, ship for `pr`.

### US-21 Ask points an unconfigured project at setup
**As a** **developer** in a project without Bedrock's layout file, **I want** `/bedrock:ask` to say the next step is `/bedrock:setup`, **so that** I don't start a flow that cannot run.

### US-22 Ask suggests the next step for a named spec
**As a** **developer**, **I want** `/bedrock:ask` given a *spec* to read its progress through the tracker and suggest the next step (no tickets: decompose; a non-empty *frontier*: implement; all done: ship, then retro), **so that** I can pick up a *spec* across sessions.

No other state is read.

### US-23 Ask reroutes the on-ramps and defers the rest
**As a** **developer**, **I want** `/bedrock:ask` to send `wayfinder` to specify and `triage` and `diagnosing-bugs` to implement, and to point at `/ask-matt` for the standalone skills, the vocabulary skills and phase boundaries, **so that** routes that differ in Bedrock are right and routes that don't are not copied.

### US-24 README retires kinetic
**As a** **Bedrock maintainer**, **I want** the README's kinetic section to state that kinetic is retired, that Bedrock replaces it, and that kinetic's `ask` and `retro` map to `/bedrock:ask` and `/bedrock:retro`, **so that** a kinetic user knows where to go.

### US-25 Profiled Boards return to the standard workflow
**As a** **Bedrock maintainer**, **I want** each of the six Boards on the `mattpocock` profile (atlas, koinkids, lumiquo, exatiq, eztally, teramigo-hub) moved to Orbit's standard workflow through the Orbit CLI, never by editing issue files, **so that** they regain review and ask/answer and exatiq becomes readable again.

Status mapping: Triage → ready plus `needs-triage`; Needs Info → ready plus `needs-info`; Ready → ready; In Progress → in_progress; Done → done; Cancelled → cancelled, plus `wontfix` when the resolution was "Won't Do". Lowercase variants (koinkids) map the same way.

### US-26 Unclaimed in-progress issues are released
**As a** **Bedrock maintainer**, **I want** in-progress issues that nobody holds (lumiquo and eztally) released to ready with a comment saying why, **so that** they show in `orbit ready` again instead of sitting stuck.

### US-27 Converted repos carry Bedrock's files only
**As a** **Bedrock maintainer**, **I want** each converted repo to lose Orbit's overlay skills and the `ORBIT MATTPOCOCK` block, keep the generic Orbit instructions block, and get Bedrock's setup files, with the repo's own docs untouched, **so that** every repo has one tracker file and one workflow layer.

One commit per repo on a local `chore/bedrock-conversion` branch; nothing is pushed.

### US-28 The kinetic Board is converted too
**As a** **Bedrock maintainer**, **I want** teramigo's Board moved from kinetic's profile to the standard workflow with the same method, **so that** the last kinetic project runs on Bedrock.

Status mapping: todo → ready; running → ready with a release comment when nobody holds it; needs_decision → needs_human; blocked → todo; in_review → in_review; done, merged and released → done; done_with_concerns → done plus a `concerns` label; cancelled → cancelled. The kinetic run folders stay as a read-only archive.

### US-29 Kinetic is removed from the environment
**As a** **Bedrock maintainer**, **I want** the kinetic plugin uninstalled after the seven conversions, and a retirement notice pointing to Bedrock in the kinetic repo's README, **so that** no session loads kinetic's skills, its second Orbit MCP server or its startup hook.

Archiving the kinetic repo on GitHub is left to the **Bedrock maintainer**.

## Implementation Decisions

Single repo (bedrock) for every skill change. The conversions run in the seven product repos and on their Boards, and are operations rather than code.

- **Orbit tracker adapter** (bedrock): gains the four stock-contract sections, written in terms of the adapter's existing operations. Setup copies it verbatim as today, so new projects get the sections; setup's existing re-run refresh delivers them to old projects.
- **Optional operations.** New operations live in the Orbit adapter, or in the Orbit work-tracking adapter when they belong to a claimed ticket: publish batch; touches; ticket checks; frontier order; overlap-aware claim; submit evidence; review verdict; spec rollup; event history; delivery record; artifact link; external blocker. Every operation is optional: the adapter states the capability it needs, and a skill uses an operation only when that operation is present in the project's copy and the Board's `orbit capabilities --json` lists the capability. Otherwise the skill does what it does today. Other adapters gain nothing; skills keep never naming a tracker.
- **decompose** (bedrock): with "publish batch" present, it builds one plan (spec children, blocking edges, edge and kind labels, touches and checks) and shows the dry-run result in its existing approval step before applying.
- **implement** (bedrock): *spec mode* uses "frontier order" when reading the *frontier*, and "spec rollup" for status reports. Under *work tracking* it uses "overlap-aware claim"; the implementer runs "submit evidence"; and the merger records "review verdict" (request-changes on failure, approve after merge, replacing "move status" done). Without the review capability, the current merge-then-done flow stays.
- **ship** (bedrock): "delivery record" per repo on every ticket in that repo and on the *spec*.
- **grill and specify** (bedrock): "artifact link" for ADRs, research notes and prototypes once the *spec* exists. Grill links what it wrote only when it is given an existing *spec*.
- **setup** (bedrock): question F, when accepted on Orbit, is followed by one opt-in question for review policy rules, written to the Board's config with the diff shown first.
- **retro** (bedrock, new skill): adapted from the stock `retro` with the MIT notice, user-invoked only. The unit is one *spec*. It uses "spec rollup" and "event history" when present, and comments plus session logs otherwise. No cursor: per-ticket history over the rollup covers a whole *spec*. No runbook or release notes: `ship` owns delivery documents. The glossary gains a **Retro** entry.
- **ask** (bedrock, new skill): adapted from the stock `ask-matt` with the MIT notice, user-invoked only. Static map plus two checks: whether the layout file exists, and a named *spec*'s rollup or fetch.
- **README** (bedrock): kinetic section becomes a sunset notice; the "dropped" list loses `ask`; the skills table gains retro and ask.
- **Conversions** (seven product repos and their Boards):
  1. Edit the Board config (Orbit's documented way to drop a profile): remove the profile record and set a temporary workflow holding both the old and the standard status names, with one temporary transition per target status.
  2. Transition every issue through the CLI, by the mappings in US-25 and US-28.
  3. Remove the temporary workflow so the Board falls back to Orbit's standard template.
  4. `orbit doctor` must report healthy.

  The repo files change on a local branch.
- **Order:** US-01 ships before any conversion (teramigo-hub relies on triage labels). The kinetic plugin is uninstalled last. Orbit's epic ORBIT-227 is independent; conversions do not wait for it.

## Testing Decisions

- A good test observes external behaviour only: the Board's state after a skill run (`orbit show`, `orbit tree` and `orbit history` with `--json`) and the files the skill wrote. Never the skill's wording.
- **Seam 1: headless skill run against a scratch workspace with a scratch Orbit Board.** This is the main seam. It catches: wrong or missing adapter operations, capability gating, batch atomicity (a forced failure leaves nothing), the review loop's transitions, and retro's event-to-category mapping on a planted history. It misses: interactive quiz behaviour, and real-repo noise.
- **Seam 2: the same run on the local tracker.** It catches regressions where an Orbit-only operation leaks into other trackers. It misses: GitHub-, Jira- and Linear-specific behaviour.
- **Stock-contract check:** run stock `to-tickets` and `triage` headless against a project set up by Bedrock on Orbit, and assert they create and label issues through the four sections.
- **Conversions:** no automated test. Each conversion records before and after status counts and the `orbit doctor` result in a verification note.
- **Prior art:** the README's "Status" section (headless runs against scratch two-repo workspaces and a scratch Board) and the standards-review verification notes, which use a planted input and an answer key written by a different agent.

## Threat Model

- **Assets:** the issue data and history of seven Boards; the working trees of seven repos; the owner's Claude environment (installed plugins, hooks); the repos on GitHub.
- **Actors and trust boundaries:** the owner, and agents running Bedrock skills. Issue bodies, comments and session logs are data written partly by agents; retro and ask read them.
- **Abuse cases and mitigations:**
  - A conversion loses or corrupts statuses. Every move goes through the CLI, so it is recorded in history. The Board is a Git branch, so a conversion commit can be reverted. Doctor must be healthy before moving on, and counts are recorded before and after.
  - A conversion deletes files the owner wrote. It removes only files carrying Orbit's managed marker and the marked block, and shows the diff before committing.
  - Work escapes to GitHub unreviewed. Conversions commit locally and push nothing; Board host sync is not enabled by this work.
  - A wrong batch floods a Board. Dry run first, the user approves, and the batch is all-or-nothing.
  - Policy rules lock work in a state no one can leave. They are opt-in, and a refused work-tracking call switches *work tracking* off for the run, as today. The max-attempts cap escalates to a person rather than blocking.
  - Text in an issue or log steers retro or ask (prompt injection). Both treat that text as data, propose rather than act, and retro writes nothing unless asked.
  - Uninstalling kinetic removes something still in use. It happens last, after all seven conversions, and its parts (skills, MCP server, hook) are listed before removal.

## Non-functional Requirements

- **Compatibility:** non-Orbit trackers and Boards without a capability behave exactly as today. Orbit 0.18 already provides every capability used, so no Orbit release is required.
- **Idempotency:** batch reruns match existing source keys; a setup re-run only offers diffs; a conversion re-run on a converted Board finds nothing to move.
- **Consistency:** a ticket closes only after its merge (US-10); a batch is all-or-nothing (US-04).
- **Performance:** retro makes one rollup call plus one history call per ticket of the *spec*; ask makes at most one tracker read.
- **Observability:** the Board history records every conversion move and review verdict; `orbit doctor` checks every converted Board.
- **Migration and rollback:** Board conversions revert through the Board's Git history; repo changes stay on a local branch until the owner merges them.
- **Data retention and privacy:** kinetic run folders are kept read-only; nothing leaves the machine.

## Acceptance Criteria

- [ ] On a project set up by Bedrock on Orbit, the tracker file contains the four stock headings verbatim, and stock `to-tickets` and `triage` complete a headless run using them.
- [ ] A setup re-run on a project with an older Orbit tracker file offers the four sections as a diff.
- [ ] On the local tracker, decompose, implement, ship and retro produce the same Board and file results as before this change.
- [ ] Decompose on a scratch Orbit Board shows a dry-run result, writes nothing before approval, and after approval creates all tickets, edges, labels, touches and checks in one Board commit. A forced failure mid-plan leaves the Board unchanged.
- [ ] *Spec mode* on a scratch Board with *work tracking* dispatches the critical-path ticket first, refuses to run two tickets with overlapping touches at once, records submit evidence for every ticket, and approves each ticket only after it is merged into the *integration branch*.
- [ ] A ticket given request-changes returns to in_progress and is re-dispatched; exceeding the attempts cap moves it to needs_human.
- [ ] Ship records a delivery property per repo on each ticket and on the *spec*.
- [ ] An ADR written during grill or specify appears as an adr link on the *spec*.
- [ ] A non-issue blocker is stored in the external-blocker field, and the issue is absent from `orbit ready` until it is cleared.
- [ ] Setup offers policy rules only after *work tracking* is accepted on Orbit, and writes them only on yes.
- [ ] `/bedrock:retro` on a scratch *spec* with a planted history ranks findings under the stock categories plus Spec and decomposition, maps each planted event to its category, and writes nothing.
- [ ] `/bedrock:retro` on the local tracker completes from comments and session logs.
- [ ] `/bedrock:ask` names `/bedrock:setup` when the layout file is missing; given a *spec*, it suggests decompose, implement, or ship then retro according to the *spec*'s state.
- [ ] `/bedrock:ask` routes wayfinder to specify and triage and diagnosing-bugs to implement, and points at `/ask-matt` for the standalone skills, the vocabulary skills and phase boundaries.
- [ ] The README states kinetic is retired, maps kinetic's ask and retro to Bedrock's, and lists retro and ask among the skills.
- [ ] The glossary has a Retro entry.
- [ ] For each of the seven Boards, `orbit doctor` reports healthy, the Board config has no profile record and no custom workflow, and every issue's status follows US-25 or US-28. Before and after counts are recorded in a verification note.
- [ ] No issue in lumiquo or eztally is in_progress without a claim, and each released issue carries a release comment.
- [ ] No converted repo contains Orbit overlay skills or an `ORBIT MATTPOCOCK` block; each has Bedrock's setup files and one local `chore/bedrock-conversion` commit; nothing was pushed.
- [ ] The kinetic plugin is no longer installed, and the kinetic repo's README carries the retirement notice.

## Out of Scope

- Orbit code changes (epic ORBIT-227 on Orbit's Board).
- A workflow-migration command in Orbit.
- Triage support in Bedrock: stock `triage` with the tracker file covers it.
- Board-wide retros and a `changes` cursor.
- Runbooks and release notes in retro.
- The four stock-contract sections for non-Orbit adapters.
- Archiving the kinetic repo on GitHub.

## Further Notes

- The stock-contract gap exists for every Bedrock adapter, not only Orbit: a Bedrock project on GitHub also gives the stock skills no "publish" or "fetch" section. Worth a follow-up spec.
- Decisions come from a grilling session on 2026-12-11 (Q1–Q29).
- Kinetic is sunsetted; Bedrock is its successor.
