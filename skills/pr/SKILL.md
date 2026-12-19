---
name: pr
description: "Open the draft PRs for a finished spec or ticket set across the workspace's repos: merge order from the tickets' blocking edges, developer-oriented bodies, sibling PRs linked. Use after the work is done and before review."
disable-model-invocation: true
triggers: [user]
---

# PR

When a Claude feature this skill names is missing or unusable in your harness — no Skill tool, no multiple-choice tool, no parallel sub-agents, or a refused action — follow the fallback in [the capability map](../harnesses.md) (ADR 0007).

Turn a finished spec or ticket set into a set of draft PRs, one per repo, opened in merge order with each PR linking its siblings and dependencies.

Adapted from kinetic's `ship` skill. Kinetic read repos, branches, tickets, rulings and verify results from run state; anvil has none of that, so everything comes from the tracker tickets, `layout.md` and the repos themselves.

The deterministic steps are scripted in `scripts/ship.py`, relative to this installed SKILL.md: it parses the `origin` remote, normalizes the existing-PR lookup and computes the merge order from declared edges, printing JSON. Resolve its absolute path once as `<helper>` and call it with `python3 -B`; do not redo those steps by hand. Python 3.9+ and Git are required; the `prs` lookup also needs `gh` or `glab` matching the remote's host.

## Read first

- `docs/agents/layout.md` and `docs/agents/issue-tracker.md`. If one is missing, tell the user to run `/anvil:setup-project` and stop.
- The spec or tickets the user names. With no argument, ask which spec or tickets to ship.

## Rules

- Drafts only. Never merge a PR, mark one ready, or push to the base branch; push only the branch being shipped.
- Never edit a PR that existed before this ship run.
- Run git and the PR CLI against an explicit repo path (`git -C <path>`); the shell's working directory is not kept between calls.
- Write body files under `.scratch/<feature>/pr/`, never `/tmp`.
- No AI attribution in commits or PR bodies. No emojis.
- A push or PR confirmation prompt is the expected gate. A denial is final: report it, do not retry another way.

## 1. Collect the tickets

The argument is a spec reference (local tracker: the `.scratch/<feature>/` folder; remote: the spec issue) or a list of ticket references. Expand a spec to its tickets:

- **Local tracker:** every file in `.scratch/<feature>/issues/`; the front matter carries `parent` and `delivers` (the spec's `US-NN` story ids), `repo`, `status`, `kind`, `blocked_by`, `ships_with`. A ticket belongs to the spec when its `parent` or `delivers` names a story id in that spec; a `US-NN/AC-NN` entry in `delivers` names the story `US-NN` (criterion ids: `skills/setup-project/trackers/README.md`).
- **Remote tracker:** fetch the spec with the adapter's "fetch" and list the tickets that are its child issues (sub-issues, children or whatever the adapter exposes); read each one's `repo`, `parent` and `delivers` with the adapter's `ticket fields`. A ticket belongs to the spec when those ids name stories in the spec body (a `US-NN/AC-NN` entry names its story, as above). If the adapter gives no way to enumerate them, ask the user for the ticket refs.

Keep only tickets whose status is done or merged (the adapter's `names.status.done`/`merged`) and whose `repo` names a repo in `layout.md`. List what was left out and why. A not-done agent ticket or an open human ticket is not a reason to stop: it is a merge blocker and goes into that repo's WARNING alert.

## 2. Repos, branches, merge order

- One PR per repo that has shipped tickets. Repo names and paths come from `layout.md`.
- Branch and base per repo: default to the repo's current branch (never its remote default) and the remote's default branch as base. If a repo's work sits on several branches, ask which to ship. Confirm the branch/base pairs with the user in one table before writing bodies.
- Merge order: build the repo DAG from `blocked_by` edges between tickets of different repos. A `merge` or `release` edge means the blocked ticket's repo ships after the blocker's; a `snapshot` edge orders the same way and is noted as pinned. Repos with no edges between them keep the order the user gave or alphabetical: pass them to the helper in that order. Dependency files (`pom.xml`, `package.json`, `build.gradle`) may suggest candidate edges to confirm with the user, but only declared ticket edges go in.
  Feed the resolved edges to `python3 -B <helper> order` on stdin as `{"repos": [...], "edges": [{"repo": <later repo>, "after": <earlier repo>, "type": "merge|release|snapshot"}], "groups": [ships-with member lists]}`; it prints the order, each repo's merge `positions` and any `cycle`. A non-empty `cycle` means two repos each wait on the other: stop and show it. An `error` means the input contradicts itself (a group that would move a repo past its dependent, an edge outside the shipped set): show it and ask the user to fix the declarations.
- `ships_with` groups merge at the same position (the helper's `positions` give it) and get the "Merge together with" line in every member's body.

## 3. Pre-flight, per repo in merge order

1. `git -C <path> status --porcelain`. Uncommitted changes mean work was left behind: stop and show them.
2. `git -C <path> fetch origin <base>`.
3. Look up PRs already on the head branch: `python3 -B <helper> prs <path> <branch>`. It reads the `origin` remote, picks the PR CLI (`gh` for GitHub, `glab` for GitLab) and prints one normalized `state`; its `slug` is the `<org>/<repo>` used in `<org>/<repo>#<n>` references (`python3 -B <helper> remote <path>` prints the same parse when only the remote is needed).
   - `open`: an **open** PR is reused: record its URL, do not push or edit it. It still counts in other PRs' Depends on and Related PRs.
   - `closed`: only **merged or closed** PRs exist: skip the repo and report it; do not open a second PR from the same branch.
   - `unknown`: the lookup failed: an unknown answer is not "no PR". Show the error and ask whether to retry or skip the repo.
   - `none`: the repo needs a PR.
   - `unsupported`: a remote that is neither GitHub nor GitLab: write the bodies anyway and hand the user the push and PR commands.

Title: `<spec reference>: <spec title>` — for a local spec, the feature name and the spec's title; for a remote spec, the adapter's ticket reference and the spec issue's title.

## 4. Write the bodies

For each repo that needs a PR, in merge order, read its change against the base (read-only):

```
git -C <path> log origin/<base>..<branch> --oneline
git -C <path> diff origin/<base>..<branch> --stat
git -C <path> diff origin/<base>..<branch>
```

Also read the repo's tickets (title, acceptance criteria, comments — evidence of what was verified) and the bodies already written this run, to keep terminology consistent. If the repo has `.github/pull_request_template.md` (or `.gitlab/merge_request_templates/`), keep its extra sections after Description. Write the body (template below) with the `<<RELATED_PRS>>`, `<<DEPENDS_ON>>`, `<<MANUAL_STEPS>>` and `<<SHIPS_WITH>>` placeholders left in place: PR numbers do not exist yet, and the WARNING alert's "Merge together with" line waits for step 5. The `.placeholders.md` file keeps every marker, including for sections that are empty so far, so the backfill can rebuild them; the posted `.md` drops a section whose placeholder fills empty. Save both to `.scratch/<feature>/pr/<repo>.md` and `<repo>.placeholders.md`.

**Review loop before saving.** Re-read the draft as a teammate who has seen neither the diff nor the tickets, fix what fails, and re-read, up to 3 rounds:

- Is it understandable without opening the code? Spell out acronyms and internal shorthand on first use; never cite IDs the reader cannot open.
- Is every "this" and "it" unambiguous, and every number labeled with what it counts?
- Does each design decision state a reason, and each attention point say what to do about it?
- Is anything claimed that the diff, tickets or test runs do not support? Remove it or move it to Unverified / gaps.
- Is anything redundant or implementation-level? Cut it.

Do not guess a rationale. If the diff does not show why a decision was made, state the decision and its observable effect, and list it as unverified rationale for the final report.

## 5. Confirm, push, create

Show one table before the first push: repo, branch, title, base, PR action (create / reuse / skip), and Depends on. This lets the user catch a wrong title or base before anything leaves the machine.

Then for each repo that needs a PR, in merge order:

1. Copy the body from `<repo>.placeholders.md` and fill the placeholders with what is known so far (see below), write it back to `<repo>.md`.
2. Push and open the draft:

```
git -C <path> push -u origin <branch>
gh pr create --draft --base <base> --head <branch> --title "<title>" --body-file <repo>.md        # GitHub
glab mr create --draft --source-branch <branch> --target-branch <base> --title "<title>" --description-file <repo>.md  # GitLab; check `glab mr create --help` for the draft flag on the installed version
```

3. Record the PR URL and number. Later repos' Depends on, Related PRs and Ships with use it.

## 6. Backfill

An early PR cannot list siblings created after it. Once all PRs exist, for each PR **created in this run** whose Related PRs or Ships with is now incomplete, rebuild its body from `<repo>.placeholders.md` with the complete lists, write it to `<repo>.md` and update the PR (`gh pr edit <url> --body-file <repo>.md` or the `glab` equivalent). Skip when fewer than two PRs exist.

## 7. Record delivery

Optional operation "record delivery" (gated as in `skills/setup-project/trackers/README.md`, "Optional operations"). For each repo with a PR (created or reused), run it with the repo's branch and PR URL on every ticket in that repo and on the spec. Without it, skip.

## 8. Report

| # | Repository | Status | PR |
|---|---|---|---|
| 1 | <repo> | Created / Already existed / Skipped (merged, closed, lookup failed) | <url> |

Then the merge order with edge types (`api -> web (snapshot)`), every unverified rationale so the author can fill it in before review, and any skipped upstream repo that leaves a downstream PR with a missing dependency.

End with one `/steward` line per PR opened in this run, each naming the repo path to open it in, as `- /steward in <repo path>`. A PR that already existed gets no line. Write these lines only when you have a `/steward` command in front of you, judged from the tools you can see with no harness detection (ADR 0007); otherwise write none.

## PR body template

| Placeholder | What fills it |
|---|---|
| `<<TICKETS>>` | One line per ticket merged into this repo, as `- <ref> - <title>`, using the adapter's "ticket reference" operation for `<ref>`. |
| `<<DESCRIPTION>>` | 2-4 lines: what changes in this repo and why, in terms of behavior and responsibility. |
| `<<DESIGN_DECISIONS>>` | A table: `\| Decision \| Why \|` header, then one row per decision. Skip a decision with no real alternative; omit the subsection for a trivial change. |
| `<<ARCHITECTURE>>` | A `text` fenced ASCII diagram of the implementation architecture, ending with the legend line `* = changed in this PR`. |
| `<<ATTENTION_POINTS>>` | A `> [!WARNING]` alert with merge blockers and temporary pins (only if any), then bullets: `**Risk:**` (one-way or two-way door; blast radius narrow / moderate / wide), what a reviewer or deployer must know, `**Evidence:**` (before vs after, plus the verify command and its result), `**Unverified / gaps:**`. |
| `<<RELATED_PRS>>` | See below. |
| `<<DEPENDS_ON>>` | See below. |
| `<<MANUAL_STEPS>>` | Open human tickets among the shipped set or related to this repo's tickets, one `**Manual steps:**` bullet each: `- <ref> - <title>`. A ticket this repo's tickets are blocked by also goes into the WARNING alert. None: drop the bullet. |
| `<<SHIPS_WITH>>` | `Merge together with: <org>/<repo>#<n>, ...`, repeated in the WARNING alert. Omitted for a repo in no group. |

A section whose placeholder fills empty is dropped together with its heading. Unknown `<<NAME>>` placeholders stay as they are and are listed in the ship report.

```
<<DESCRIPTION>>

<<TICKETS>>

#### Design decisions
<<DESIGN_DECISIONS>>

#### Architecture
<<ARCHITECTURE>>

#### Depends on
<<DEPENDS_ON>>

#### Related PRs
<<RELATED_PRS>>

#### Attention points
<<ATTENTION_POINTS>>
<<MANUAL_STEPS>>
```

### Depends on and Related PRs

- `<<DEPENDS_ON>>`: the PRs of the repos this repo depends on (its upstream repos in the merge order), as a task list, lowest level first. None: remove the whole section.

  ```
  - [ ] <org>/<repo>#<n>
  ```

- `<<RELATED_PRS>>`: every other PR of this ship run known so far that is not under Depends on, as table rows with the merge order position, the edge type and one phrase on the relationship. None yet: remove the whole section (backfill adds it later).

  ```
  | PR | Merge order | Relationship |
  |---|---|---|
  | <org>/<repo>#<n> | 2 of 3 (snapshot) | consumes the new client from this PR |
  ```

Add one line under Description in every body when there are two or more PRs: "Merge in this order: <repo>, <repo>, ...".

### Writing rules

- **For developers, concisely.** No coding details: no lists of files, classes touched or renamed variables; the diff shows that. Name a class or method only when it is an entry point or seam someone must know to follow the flow.
- **Tickets**: one line per ticket merged into this repo, each reference and title as the tracker adapter's "ticket reference" operation gives it. Do not branch on a named tracker.
- **Manual steps**: data the skill fills, never invented. An open human ticket this repo's tickets are blocked by goes into the WARNING alert as a merge blocker; one that is only related is listed under Attention points but is not a blocker.
- **Attention points**: the alert holds merge blockers only: an upstream PR that must merge first, an open human ticket this repo's tickets are blocked by, an agent ticket of this repo not yet done, and "Merge together with: ..." (from Ships with). Risk: a two-way door can be walked back, a one-way door (destructive or hard to reverse) cannot; the blast radius is the scope of impact. Evidence comes from what was actually run and recorded on the tickets: the command, exit code and test counts, and the failing-then-passing test where a ticket shows one. Never invent counts. Other bullets only when they change how someone reviews, merges or deploys.
- About 40 lines or fewer excluding the diagram. Bullets over paragraphs. Drop any section that ends up empty; never leave a blank heading.
- GitHub markdown for readability, not decoration: tables for decisions and related PRs, the alert for merge blockers only, task lists for dependencies, `<org>/<repo>#<n>` shorthand so links autolink, backticks for identifiers. Long evidence goes in `<details><summary>...</summary>`. No headings deeper than `####`.
- No CI directive lines; Depends on and the merge order carry the dependency.

Adapted from mattpocock/skills (`pr`), MIT License. It takes the door and the blast radius. Ported from kinetic's ship skill. The `scripts/ship.py` helpers adapt ideas from investor-toolkit's open-multi-repo-prs (remote parsing, three-state PR lookup, dependency ordering); the implementation is original.
