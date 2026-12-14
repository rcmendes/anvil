# Comments: issues-qebwtg

<!-- orbit:comment {"author":"rodrigomendes","created_at":"2026-12-12T01:08:02.810205Z"} -->
Assessed investor-toolkit's open-multi-repo-prs (~Downloads). Extracted three helpers justified by concrete fragility as skills/ship/scripts/ship.py (32 stdlib tests): remote parsing (origin URL -> host/slug, incl. self-hosted GitLab subgroups), PR lookup normalization (gh/glab -> open|closed|none|unknown|unsupported; a failed lookup is never 'none', unrecognized states are 'unknown'), and graph validation (declared typed edges -> order/positions/cycle; exit 1 on cycle, exit 2 on contradictory groups/edges). Rejected: worktree discovery (layout.md owns scope), repo categories, dep-file edge inference (advisory only), Jira/strategy/subagent machinery (contradicts draft-only). Cycle still stops the run; source's category-order fallback not ported. Provenance: ideas reused, original implementation, no downloaded code; credited in SKILL.md and script docstring. Committed as cb361e3 on main.
<!-- /orbit:comment -->

<!-- orbit:comment {"author":"rodrigomendes","created_at":"2026-12-12T01:13:32.230803Z"} -->
PR opened: https://github.com/rcmendes/bedrock/pull/27 (branch ticket/issues-qebwtg). Commit re-authored as 527bc96; earlier reference cb361e3 is the same change.
<!-- /orbit:comment -->

<!-- orbit:comment {"author":"rodrigomendes","created_at":"2026-12-12T01:15:06.629159Z"} -->
Merged via PR 27 (merge commit 674e403).
<!-- /orbit:comment -->
