# Tracker adapters

One file per tracker. `anvil:setup-project` copies the chosen adapter's operations into the project's `docs/agents/issue-tracker.md` and records its settings there (for example `github_repo`, or `jira_project`).

Every adapter defines the same operations (`orbit.md` also carries the four sections Pocock's stock skills look up by heading), so skills never name a tracker: create spec, create child, link blocker, link after, link ships-with, link related, set kind, move status, assign to user, fetch, comment, ticket reference, ticket fields. Label and status names come from the adapter's "Default names" block.

## Ticket fields

Every ticket carries three fields that a remote tracker has no native place for: `repo` (a repo name from `layout.md`; none for a human ticket with no repo), `parent` (the `US-NN` id of its main story; none for pure prefactoring) and `delivers` (other `US-NN` story ids it also completes, and the criterion ids it delivers). A criterion id is `US-NN/AC-NN`: the story id and the `AC-NN` id from the spec's `- [ ] US-NN AC-NN` line. It names its story `US-NN` and also covers it. The adapter's `ticket fields` operation writes them when the ticket is created and reads them back on fetch. The tracker's own parent is the spec issue, never a story.

An adapter with no structured place for them writes this trailer as the last line of the ticket body, leaving out any part that does not apply:

`Anvil: repo <repo>; parent <US-NN>; delivers <US-NN>, <US-NN/AC-NN>`

Nothing else about the ticket's fields or edges goes in the body.

| Adapter | Access |
|---|---|
| `github.md` | `gh` CLI |
| `gitlab.md` | `glab` CLI |
| `jira.md` | Atlassian MCP |
| `linear.md` | Linear MCP |
| `orbit.md` | `orbit` CLI |
| `local.md` | files under `.scratch/<feature>/` |
| `other.md` | the user's own description |

`orbit.policy-rules.md` is not an adapter: it holds the Board policy rules that setup-project offers once, after work tracking is accepted on Orbit.

The GitLab adapter is written from the `glab` docs and untested.

A tracker that supports work tracking may also ship `<tracker>.work-tracking.md` (today only `orbit.work-tracking.md`). Setup copies it to `docs/agents/work-tracking.md` when the user opts in. Its operations: claim, claim in worktree, heartbeat, checkpoint, ask, answer, finish, takeover. It also has an `## Optional operations` section (claim without overlap, submit, review verdict), gated as below with `docs/agents/work-tracking.md` as the project's copy. An optional operation may add one condition on the same `orbit capabilities --json` output, stated in its section.

## Optional operations

An adapter may add an `## Optional operations` section after its required operations (before any Default names block). Each entry is a `### <name>` heading, like the required ones, and its first line declares the capability it needs:

`Requires capability: <capability>`

`<capability>` is a name `orbit capabilities --json` lists (Orbit is the only tracker with such a listing today). An adapter with no optional operations leaves the section empty, with the line `None.`

Rule for every skill: use an optional operation only when both hold, otherwise behave exactly as without it, with no error and no mention to the user:

1. the project's copy of the adapter (`docs/agents/issue-tracker.md`) has that operation, and
2. the tracker reports the capability: for Orbit, `orbit capabilities --json` returns `ok` and lists it. A tracker with no such listing never reports one, so its optional operations stay unused.

A project whose copy predates the operation, or a Board that does not report the capability, takes the existing path. Required operations are never gated.

Setup copies the optional section with the rest of the adapter, and its re-run refresh picks up optional operations added later.
