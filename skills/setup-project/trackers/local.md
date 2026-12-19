# Tracker adapter: local

Access: files only. Nothing to install. Everything lives under `.scratch/<feature>/` in the repo (multi-repo: in the workspace folder, with `repo:` naming where the work happens).

```
.scratch/<feature>/
├── spec.md          # the whole spec, user stories inline as "### US-01 <title>" headings
├── issues/          # one file per ticket: 01-<slug>.md, numbered in dependency order
└── README.md        # generated table of every ticket with status
```

There is no `stories/` folder and no story files: a story is a heading in `spec.md`.

Body limit: none

**Writing `README.md`.** Read it first if it exists; never overwrite it unread. The generated table sits between `<!-- anvil:table -->` and `<!-- /anvil:table -->`; rewrite only what is between those markers and keep everything else. If the file exists without the markers, keep its text, append the markers and table at the end, and tell the user. Create the file with the markers only when it does not exist. Table columns, in order: `id`, `title`, `type`, `status`, `kind`, `repo`, `parent`; one row per ticket in file order, with the parent story id (`US-NN`) in `parent`; leave a cell empty when the field is absent.

Every ticket file starts with YAML front matter. The agent edits it directly and keeps the keys in this order.

```yaml
---
id: 01-export-endpoint     # file name without extension
title: Export endpoint
type: ticket               # always ticket
status: todo               # todo | running | blocked | done | merged
kind: agent                # agent | human
repo: api                  # name from docs/agents/layout.md; omit for a human ticket with no repo
spec: export-statements    # the feature folder
parent: US-01              # US-NN id of the main story: a heading in spec.md
delivers: []               # other US-NN story ids (headings in spec.md) this ticket also completes, plus US-NN/AC-NN criterion ids (see trackers/README.md)
blocked_by: []             # list of {id, type}; type is snapshot | merge | release
after: []                  # soft precedence, ids
ships_with: ""             # group name; tickets that must merge together
related: []                # ids worth reading together
touches: []                # repo-relative paths the ticket expects to edit
labels: []
assignee: ""
updated_at: 2026-01-01
---
```

Set `updated_at` on every write. A ticket is **ready** when its status is `todo` and every `blocked_by` id is `done` or `merged`.

## Operations

### create spec
Create `.scratch/<feature>/` with `spec.md`, which holds the stories inline. The folder is the parent reference.

### create child
Write the ticket file under `issues/` with the front matter above, then the body: What to build, then a `- [ ]` acceptance checklist. The body is written as given: Markdown (bold, italic, lists) passes through untouched, nothing is escaped or flattened. Number tickets from `01` in dependency order.

### link blocker
Add `{id, type}` to `blocked_by` in the blocked ticket.

### link after
Add the id to `after`.

### link ships-with
Set `ships_with` to the same group name on every ticket in the group.

### link related
Add the id to `related`.

### set kind
Set `kind`.

### move status
Set `status` and `updated_at`. A user may mark a human ticket `done` by editing the file; accept it.

### assign to user
Set `assignee`.

### fetch
Read the file. To list work, scan `issues/*.md` front matter.

### comment
Append a line under a `## Comments` heading at the end of the file.

### ticket reference
A ticket's id is its file name without extension (`01-export-endpoint`). `parent` and `delivers` use story ids (`US-01`), which are the `### US-01 <title>` headings in `spec.md`; a story has no file or id of its own beyond that heading. `delivers` also takes `US-NN/AC-NN` criterion ids, defined in the adapter contract (`README.md` in this folder).

### ticket fields
The front matter's `repo`, `parent` and `delivers`. No trailer line.

## Default names

```json
{
  "kind": {"agent": "agent", "human": "human"},
  "edge": {"snapshot": "snapshot", "merge": "merge", "release": "release"},
  "after": "after",
  "ships_with": "ships_with",
  "related": "related",
  "status": {"todo": "todo", "running": "running", "done": "done", "merged": "merged", "blocked": "blocked"}
}
```
