# Comments: issues-kyf3ch

<!-- orbit:comment {"author":"claude","created_at":"2026-12-10T19:29:44.064569Z"} -->
Decision table (approved by the user):

| Skill | Decision | Reason |
|---|---|---|
| ship | Port | Cross-repo merge order and linked draft PRs; Pocock's pr only writes a body. |
| map | Drop | No such skill in kinetic 0.8.3; bedrock:boot loads the workspace map. |
| discover | Drop | setup records topology, boot loads it; cloning assumes kinetic's project folder. |
| run | Drop | Orchestrator for gates and state files, which bedrock excludes. |
| cleanup | Drop | Works on run directories; orbit claim --worktree covers worktrees. |
| catalog-setup, catalog-refresh | Drop | Catalog is learned from kinetic runs; revisit if missed. |
| bare-clone, bare-refresh | Drop | Depend on the bare-repos project layout. |
| doctor | Drop | No CLI to check; setup reports what is missing. |
| status | Drop | Renders run state, which bedrock has none of. |
| update | Drop | claude plugin update does this. |
| start, ask | Drop | Route into kinetic runs and project folders. |
| implement | Drop | Pocock's tdd covers building a well-specified ticket. |
<!-- /orbit:comment -->

<!-- orbit:comment {"author":"claude","created_at":"2026-12-10T19:29:47.830390Z"} -->
Table recorded; ship port filed as ISSUES-27.
<!-- /orbit:comment -->
