---
title: Test the Linear adapter end to end
status: ready
key: ISSUES-12
type: task
priority: low
parent: issues-ms9zrt
repository: anvil
reporter: rodrigomendes
source_key: bedrock:linear-test
created_at: 2026-12-10T18:28:19.549990Z
updated_at: 2026-12-11T12:51:38.980706Z
---

Ported from kinetic, never run in bedrock.

## Acceptance criteria
- [ ] specify then decompose publish to a scratch Linear team
- [ ] Relations and workflow states work as the adapter says

## Single-file spec (added from ISSUES-40)
When this runs, the Linear adapter must also work with the single-file spec design:
- The spec issue body holds the user stories as `### US-NN` headings; stories are no longer child issues. Tickets are the only children.
- Markdown in the body (bold actors, italic glossary terms) must be passed through and render in Linear, or the gap is recorded.
- Record Linear's description size limit in the adapter and confirm specify's length check uses it.
- Remove or mark unused the adapter's "create child" use for stories.

## Added acceptance criteria
- [ ] specify then decompose against Linear creates one spec issue and ticket children only
- [ ] The highlighting renders, or the limitation is documented
- [ ] The body limit is documented in the adapter