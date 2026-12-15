# Tracker adapter: GitHub

Access: the `gh` CLI, version 2.94.0 or newer (the release that added `--parent` and `--blocked-by`; verified on 2.106). Sub-issues need github.com or GHES 3.17+, and blocked-by relationships need GHES 3.19+. Required setting: `github_repo` (`org/repo`), the one repo that holds every issue, because work can span several repos. Pass it as `--repo <github_repo>` on every call.

Body limit: 65536 characters

This number is unverified against GitHub's docs, which do not state it; the API error "Body is too long (maximum is 65536 characters)" is the only evidence found. It applies to the spec issue body, which holds every story.

Markdown: bodies pass through unchanged, so bold, italic and `### US-NN` headings render on GitHub. Always use `--body-file`; never shell-escape, flatten or re-wrap the body, and never pass long bodies through `--body`.

Label rule: before any `--label` or `--add-label`, check that the label exists with `gh label list --repo <github_repo>`. When one is missing, report it and ask the user (or offer to create it, on the user's yes); never create a label silently with `gh label create`.

## Operations

### create spec
`gh issue create --repo <github_repo> --title ... --body-file <file>`. Creates the spec issue; its body holds the stories as inline `### US-NN` headings. Keep the issue number as the parent reference. Stories are never separate issues.

### create child
Tickets only: `gh issue create --parent <n> --body-file <file>` with the kind label attaches the new ticket as a sub-issue. Do not use it for stories.

### link blocker
Use the native relationship: `gh issue create --blocked-by <n>` for a new issue, or `gh issue edit <m> --add-blocked-by <n>` for an existing one Also add the edge label (`names.edge.<snapshot|merge|release>`) to the blocked issue with `gh issue edit --add-label`.

### link after
Add a line `names.after` with `#n` substituted for the earlier issue's number to the body of the later issue (`gh issue edit --body`), keeping the rest of the body.

### link ships-with
Add the label `names.ships_with` with `<group>` substituted to every issue in the group.

### link related
Add a line `names.related` with `#n` substituted for the related issue's number to the body of the issue.

### set kind
Set the label `names.kind.agent` or `names.kind.human` with `gh issue edit --add-label` / `--remove-label`.

### move status
GitHub issues are only open or closed, so status is a label. Remove any other `names.status.*` label from the issue, then add the one named by `names.status.<role>`. For `todo`, `running` and `blocked`, also run `gh issue reopen` if the issue is closed. For `done` and `merged`, close it with `gh issue close`.

### assign to user
`gh issue edit <n> --repo <github_repo> --add-assignee @me`. Use it for human tickets.

### fetch
`gh issue view <n> --repo <github_repo>`: title, body, labels, state.

### comment
`gh issue comment <n> --repo <github_repo> --body ...`.

### ticket reference
`#n` inside `github_repo`, or `<github_repo>#n` from another repo's PR.

### ticket fields
The trailer line defined in this folder's `README.md`, as the last line of the ticket body; read it back from the body on fetch.

## Default names

```json
{
  "kind": {"agent": "kind:agent", "human": "kind:human"},
  "edge": {"snapshot": "edge:snapshot", "merge": "edge:merge", "release": "edge:release"},
  "after": "After: #n",
  "ships_with": "ships-with:<group>",
  "related": "Related: #n",
  "status": {"todo": "To Do", "running": "In Progress", "done": "Done", "merged": "Done", "blocked": "Blocked"}
}
```
