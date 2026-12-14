---
title: 'Redesign specify: single-file spec with rich-Markdown stories; drop spec-view; update trackers'
status: done
key: ISSUES-40
resolution: completed
type: epic
priority: medium
repository: anvil
reporter: rodrigomendes
created_at: 2026-12-11T12:20:00.078751Z
updated_at: 2026-12-11T13:00:06.060104Z
resolved_at: 2026-12-11T13:00:06.060104Z
---

Scope to be settled by grilling (/bedrock:grill) before implementation. Goal: stories are readable in the spec itself, and reviewers see actors and glossary terms at a glance.

## Decisions so far
- Stories stop being separate files or tracker issues. They live inside the one spec, as headings with stable `US-NN` ids. Tickets are the only child issues.
- `spec-view` is dropped: it only exists to reassemble a split spec.
- `specify` stays bedrock's own skill (keeps the Adapted from line for Pocock's to-spec). It already adds Threat Model, Non-functional Requirements, Acceptance Criteria, multi-repo naming and a self-check.
- Rich Markdown in stories (actors, glossary terms highlighted) is for human reviewers first. It need not be machine-validated at the start.

## Scope
- specify: new single-file template, story format with `US-NN` ids and highlighted actors and glossary terms, updated self-check.
- Remove the spec-view skill and its README, docs and cross-references.
- decompose: read stories from the spec by id; keep parent, delivers and the coverage check working. Ticket bodies use the same highlighting of actors and glossary terms as the story they come from (carry it over when quoting a story), and get the same advisory glossary check, since a ticket can introduce a term no story names. Ticket titles stay plain text: trackers do not render Markdown in titles.
- One shared definition of the highlight convention and the glossary check (for example a reference under docs/agents/ written by setup, or one section both skills link to), so specify and decompose cannot drift.
- Local ticket template (issues/NN-*.md) and the GitHub and GitLab ticket bodies: confirm the adapters pass the Markdown through without escaping or flattening it.
- Local tracker (skills/setup/trackers/local.md): no stories/ folder; spec.md only, with the README table adjusted.
- GitHub adapter: spec issue body holds the stories; tickets are the only child issues.
- GitLab adapter: same as GitHub.
- README: update the skills table and the local tracker section.
- Glossary check in specify's self-check: (a) a term marked as a glossary term with no glossary entry, reported as undefined; (b) a known alias or synonym used instead of the canonical term, or a term used against its definition, reported as a flag with the quoted sentence. Advisory, listed in the final report, never blocking and never editing the glossary; suggest /bedrock:grill or domain-modeling for gaps. Look terms up in the glossary for the story's repo via GLOSSARY-MAP.md; fall back to all glossaries when no repo is named. Limit the check to marked terms plus known aliases to avoid false positives.

## Open questions for the grill
- Highlight syntax that renders well on GitHub, GitLab and in local files (bold actors, a term marker). Keep it plain; resolve terms through GLOSSARY-MAP.md, not embedded links.
- Tracker body size limits (GitHub issue bodies cap around 65k characters): what `specify` does for a spec that would exceed them. Verify the current limits first.
- Jira, Linear and Orbit adapters: update with this issue or follow-up issues? Orbit rendering is tracked in the Orbit repo.
- ship: its PR bodies could use the same convention. Out of scope here unless the grill decides otherwise.
- How existing .scratch specs with separate story files are handled, if at all.
- Whether any consumer other than decompose reads story files (check implement and ship).
- How much the glossary check can catch: do the glossaries carry definitions or avoid-aliases? Check how this repo's and a sample workspace's glossaries are written.

## Acceptance criteria
- [ ] A grill session settles the open questions and records any hard-to-reverse decision as an ADR
- [ ] specify produces a single-file spec with rich stories on the local tracker, GitHub and GitLab
- [ ] spec-view is removed with no dangling references
- [ ] decompose works against the single-file spec
- [ ] A ticket body carries the same highlighting as its story, and decompose reports an undefined term it introduces, without blocking
- [ ] specify and decompose both point at one definition of the highlight convention
- [ ] README and tracker docs describe the new shape
- [ ] Running specify on a scratch spec with a planted unknown term and a planted alias reports both, with the quoted sentence, without blocking publication
- [ ] Child issues exist for each part, or this epic is closed with links