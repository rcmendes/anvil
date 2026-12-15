# Tracker adapter: other

For a tracker anvil has no adapter for. Required: `tracker_description` in `docs/agents/issue-tracker.md`, the user's own prose on how to do each operation. Follow it exactly. When an operation is not covered by it, ask the user how to do it; do not guess a tool or an API.

## Operations

### create spec
As `tracker_description` says. The spec is one issue whose body holds the stories as inline `### US-NN` headings; stories are never separate issues.

If `tracker_description` states a limit on body size, record it on its own line as `Body limit: <N> characters`. With no such line, `specify` skips its size check and tells the user.

### create child
As `tracker_description` says, for tickets only; set the parent to the spec issue.

### link blocker
As `tracker_description` says, with the edge type (`snapshot`, `merge`, `release`).

### link after
As `tracker_description` says (soft precedence).

### link ships-with
As `tracker_description` says (tickets that ship together).

### link related
As `tracker_description` says.

### set kind
As `tracker_description` says (`agent` or `human`).

### move status
As `tracker_description` says, using `names.status.<role>`.

### assign to user
As `tracker_description` says.

### fetch
As `tracker_description` says.

### comment
As `tracker_description` says.

### ticket reference
As `tracker_description` says; ask the user if it names none.

### ticket fields
The trailer line defined in this folder's `README.md`, as the last line of the ticket body, unless `tracker_description` names structured fields for them.

## Default names

```json
{
  "kind": {"agent": "kind:agent", "human": "kind:human"},
  "edge": {"snapshot": "edge:snapshot", "merge": "edge:merge", "release": "edge:release"},
  "after": "after",
  "ships_with": "ships-with:<group>",
  "related": "relates to",
  "status": {"todo": "To Do", "running": "In Progress", "done": "Done", "merged": "Done", "blocked": "Blocked"}
}
```
