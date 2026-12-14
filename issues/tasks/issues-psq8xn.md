---
title: Test the Jira adapter end to end
status: ready
key: ISSUES-11
type: task
priority: low
parent: issues-ms9zrt
repository: anvil
reporter: rodrigomendes
source_key: bedrock:jira-test
created_at: 2026-12-10T18:28:19.409702Z
updated_at: 2026-12-11T12:51:38.877839Z
---

Ported from kinetic, never run in bedrock.

## Acceptance criteria
- [ ] specify then decompose publish to a scratch Jira project
- [ ] Issue types and transitions work as the adapter says

## Single-file spec (added from ISSUES-40)
When this runs, the Jira adapter must also work with the single-file spec design:
- The spec issue body holds the user stories as `### US-NN` headings; stories are no longer child issues. Tickets are the only children.
- Markdown in the body (bold actors, italic glossary terms) must be passed through and render in Jira, or the gap is recorded.
- Record Jira's description size limit in the adapter and confirm specify's length check uses it.
- Remove or mark unused the adapter's "create child" use for stories.

## Added acceptance criteria
- [ ] specify then decompose against Jira creates one spec issue and ticket children only
- [ ] The highlighting renders, or the limitation is documented
- [ ] The body limit is documented in the adapter