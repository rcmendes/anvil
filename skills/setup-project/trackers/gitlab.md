# Tracker adapter: GitLab

Access: the `glab` CLI. Required setting: `gitlab_project` (`group/project`, subgroups allowed), the one project that holds every issue, because work can span several repos. Pass it as `--repo <gitlab_project>` on every call.

Body limit: 1000000 characters

The limit comes from GitLab's instance limits docs ("Size of comments and descriptions of issues, merge requests, and epics": about 1 million characters, about 1 MB). Over the limit GitLab rejects the issue and creates nothing, so specify checks the spec length first and never truncates. Self-managed instances may set a lower limit.

Markdown: pass issue descriptions through unchanged, so bold actors, italic glossary terms and `### US-NN` headings reach GitLab as written. Always give the body as a file (`--description-file`) or on stdin; never build it inside a shell-escaped string.

Status: this adapter was written from the glab docs and is untested against a real GitLab project.

Label rule: GitLab creates a missing label on the fly when you pass `--label`. Before any `--label` or `--unlabel`, check that the label exists with `glab label list --repo <gitlab_project>`. When one is missing, report it and ask the user (or offer to create it, on the user's yes); never let a command create a label silently, and never run `glab label create` unasked.

## Operations

### create spec
`glab issue create --repo <gitlab_project> --title ... --description-file <spec.md> --yes`. The description holds the whole spec, with every user story inline as a `### US-NN <title>` heading. Stories are not separate issues. Keep the issue number (`iid`) as the spec reference.

### create child
Tickets are the only child issues. `glab work-items create --repo <gitlab_project> --type task --title ... --description-file <ticket.md> --parent <n>`: it attaches the new item as a child of the parent (experimental command; verified on glab 1.138). It has no `--label` flag, so add the kind label afterwards with `glab issue update <child> --label`. If `glab work-items create --help` has no `--parent`, or the parent cannot hold a child, see Fallbacks.

### link blocker
Use the native relationship: `glab api --method POST "projects/<url-encoded gitlab_project>/issues/<m>/links" -f target_project_id=<id> -f target_issue_iid=<n> -f link_type=is_blocked_by`, where `m` is the blocked issue and `n` the blocker. `blocks` links need GitLab Premium; on Free the API refuses them with `403 Blocked issues not available for current license` (verified on gitlab.com Free), so see Fallbacks. Also add the edge label (`names.edge.<snapshot|merge|release>`) to the blocked issue with `glab issue update <m> --label`.

### link after
Add a line `names.after` with `#n` substituted for the earlier issue's number to the description of the later issue (`glab issue update <m> --description`), keeping the rest of the description (read it with `glab issue view` first).

### link ships-with
Add the label `names.ships_with` with `<group>` substituted to every issue in the group.

### link related
Add a line `names.related` with `#n` substituted for the related issue's number to the description of the issue.

### set kind
Set the label `names.kind.agent` or `names.kind.human` with `glab issue update <n> --label` / `--unlabel`.

### move status
GitLab issues are only opened or closed, so status is a label. Remove any other `names.status.*` label from the issue with `--unlabel`, then add the one named by `names.status.<role>` with `--label`. For `todo`, `running` and `blocked`, also run `glab issue reopen <n>` if the issue is closed. For `done` and `merged`, close it with `glab issue close <n>`.

### assign to user
`glab issue update <n> --repo <gitlab_project> --assignee +<username>` (the `+` adds to the current assignees). Take the username from `glab auth status` when the user says "me". Use it for human tickets.

### fetch
`glab issue view <n> --repo <gitlab_project>`: title, body, labels, state. Add `--output json` for fields, `--comments` for the discussion.

### comment
`glab issue note <n> --repo <gitlab_project> --message ...`.

### ticket reference
`#n` inside `gitlab_project`, or `<gitlab_project>#n` from another project's merge request.

### ticket fields
The trailer line defined in this folder's `README.md`, as the last line of the ticket description; read it back from the description on fetch.

## Fallbacks

Where a native relationship (child task, "blocked by") is missing in the installed `glab` or refused by the GitLab tier, use the label or a description line instead: `Blocked by: #n` in the description, plus the edge label; for a child, a `Parent: #n` line in the child's description. Say so in the run log, naming the relationship and the fallback used. Do not invent `glab` subcommands.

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
