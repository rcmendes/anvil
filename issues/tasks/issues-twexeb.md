---
title: Scope a skill that reviews code against per-language coding standards
status: done
key: ISSUES-39
resolution: completed
type: epic
priority: medium
repository: anvil
reporter: rodrigomendes
created_at: 2026-12-11T02:58:26.172859Z
updated_at: 2026-12-11T14:42:19.646126Z
resolved_at: 2026-12-11T14:42:19.646126Z
---

Scope to be settled by grilling (/bedrock:grill) before any implementation.

## Idea
A new skill reviews code against a document of coding standards that is specific per programming language. Bedrock ships presets for some languages. Users may also bring their own standards artifacts, or add custom standards on top of the presets.

Because users can point at their own artifacts, the setup skill probably needs to ask where those artifacts live and record it (likely in docs/agents/layout.md).

## Open questions for the grill
- Relationship to code-review's Standards axis: replace it, feed it, or sit beside it? It already reads CODING_STANDARDS.md and CONTRIBUTING.md.
- Which languages ship as presets first, and who owns their content?
- Artifact format and discovery: one file per language, where, and how presets and custom artifacts combine or override each other.
- Per-repo vs workspace-wide standards in multi-repo layouts.
- What setup asks and writes (path per repo or language, opt-in or default), and how boot surfaces mismatches.
- Output: how findings are reported, and how hard rules differ from judgement calls.
- How the skill itself is verified, given there is no test suite.

## Acceptance criteria
- [ ] A grill session settles the open questions and records decisions (ADR if hard to reverse)
- [ ] Follow-up issues exist for the skill and for the setup change
- [ ] This issue is closed with a link to those issues