---
name: grill
description: "Stress-test a plan or design in a anvil workspace: loads the repo layout, then runs Pocock's grilling and domain-modeling so glossary terms and ADRs land in the right repo. Use instead of plain grilling when the project has a docs/agents/layout.md."
---

# Grill

When a Claude feature this skill names is missing or unusable in your harness — no Skill tool, no multiple-choice tool, no parallel sub-agents, or a refused action — follow the fallback in [the capability map](../harnesses.md) (ADR 0007).

Thin wrapper. It adds the workspace layout, the presentation of each round, and the research checks of step 2 (searching every repo, verifying claims about existing code); the interview logic and the glossary and ADR formats stay Pocock's.

## Steps

1. Invoke the `anvil:boot` skill with the Skill tool, and do not substitute reading the files yourself: boot also checks the paths on disk, runs the standards check and loads the glossaries. Surface any mismatch it reports before interviewing, as its own `AskUserQuestion` before the first round, with one option per source; the user decides which is right. If boot reports `layout.md` missing, say so, point at `/anvil:setup-project`, and fall back to plain `grilling`, skipping step 2.
2. If the plan touches existing code (skip for greenfield), dispatch a sub-agent to read the repos `layout.md` names and return a short summary: boundaries, key terms, and anything that contradicts the glossary. Use the summary to shape questions; never pull raw files into this context.
   - Search everywhere before accepting "not found": the sub-agent searches every repo `layout.md` names, each from its own root (multi-repo), or the whole root rather than one context folder (monorepo). It skips `.worktrees/` and `.scratch/`, so a match that exists only there is not found. A repo it cannot read is reported as `not checked`, never `not found`. Checking a user's claim against the code stays with `domain-modeling`, which already does it.
   - Verify the plan's claims about existing code: the sub-agent classifies each claim as `verified`, `unverified` or `contradicted`, citing the repo and path. Unverified and contradicted claims become questions in the next round, as step 3 says for questions that need a finding, with the finding cited in your recommended answer. A claim that spans repos needs evidence from both sides: the consumer pins the producer's package, or both the client and the endpoint exist. The spec gets no new section.
3. Invoke the `grilling` skill with the Skill tool (never improvise the interview) and run it as it defines, presenting each round as in "Presenting a round". Ask the frontier at once, at most 4 questions per round in total, whatever their format, those unblocking the most other questions first; the rest wait for the next round. Start sub-agent fact checks in parallel, under the same search rule as step 2 (no "not found" before every repo was searched; `domain-modeling` checks a user's claim against the code), and do not hold back independent questions while they run; a question that needs a finding goes in the next round, with the finding cited in your recommended answer.
4. At the end of each round, for every term settled or hard-to-reverse decision made in it, invoke `domain-modeling` to write it. Choose the destination by the repo or context the term or decision belongs to, from `layout.md`: that context's `glossary` file and `adr` folder, never a single root file in multi-repo or monorepo. A term or decision spanning several repos goes to the repo that owns it, with a one-line pointer in the others; ask the user when ownership is unclear.
5. If the user gave an existing spec issue, link each ADR, research note or prototype written during the grill from it with the optional operation "link artifact" (gated as in `skills/setup-project/trackers/README.md`, "Optional operations"). With no spec, link nothing; `/anvil:specify` links them once the spec exists.

## Presenting a round

- Before the questions, list the candidate questions research already settled, each as a one-line answer that cites the finding and names its repo (`repo: path`). Mark them `answered by research`. Tell the user they can restore any of them: a restored item is asked in the next round. The list is not a question, so it does not count against the 4-question cap.
- Questions with 2-4 discrete options: one `AskUserQuestion` call per round, up to 4 questions. Put your recommendation first, labelled "(Recommended)". Give each question a short `header` (the topic, max 12 characters) and put a one-line trade-off in each option's `description`. Use `preview` when options are code, schemas or layouts worth comparing side by side.
- Open-ended questions: `grilling`'s own block (`❓ **Qn** - **title**` / `➡️ recommendation`), after a one-line header such as `Round 2 · 3 questions`. If a round mixes both kinds, send the `AskUserQuestion` call first, then the blocks; together they stay within the 4-question cap.
- Prefix a question's title with `⚠` only when its answer is hard to reverse and would become an ADR. Use it sparingly; if most questions carry it, none do.
- Keep each question to what the user needs to decide: lead with the question, then at most two lines of context. `AskUserQuestion` has no room for more: put longer context in a short message above the call. Facts you looked up go in the recommendation, not the body.
- After the answers, say in one line what was settled and what it unblocked before the next round.

## Closing

When the frontier is empty, run one gap sweep unless the grill settled 3 decisions or fewer. Dispatch a fresh-context sub-agent with only the plan and the decisions made; no fixed checklist. It returns perspectives or branches the interview never reached, each with a one-line reason tied to this plan. If it returns gaps, ask them as one final round in the usual format; a late answer that contradicts a glossary term or ADR already written amends that file. If it returns none, say so in one line. Never sweep twice.

Then end with a table: decision, what was settled, how (clicked recommendation, written answer, answered by research or dropped by user; every candidate question ends in exactly one of these), and where it was written (repo and glossary or ADR path, or none).

After the table, recommend that the user turn the settled design into a spec by running `/anvil:specify` (Codex: `$anvil:specify`). Show the command in a code block. This next skill is user-only: do not ask whether to run it, invoke it, or dispatch it to an agent.

Beyond the gap sweep above, add no other interview rules or file formats here.
