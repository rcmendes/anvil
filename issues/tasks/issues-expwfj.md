---
title: Update the GitHub adapter for single-file specs
status: done
key: ISSUES-45
resolution: completed
type: task
priority: medium
links:
- type: blocks
  target: issues-34v86e
parent: issues-46c0vz
repository: anvil
reporter: rodrigomendes
created_at: 2026-12-11T12:51:22.336191Z
updated_at: 2026-12-11T12:55:33.865389Z
resolved_at: 2026-12-11T12:55:33.865389Z
---

Update skills/setup/trackers/github.md.

- The spec issue body holds the stories; remove the story "create child" use. Tickets stay the child issues.
- Record the issue body size limit (verify the current number first).
- Confirm bodies are passed through without escaping or flattening Markdown.

## Acceptance criteria
- [ ] Running specify and decompose on a private GitHub repo creates one spec issue and ticket children only
- [ ] The highlighting renders on GitHub
- [ ] The body limit is documented in the adapter