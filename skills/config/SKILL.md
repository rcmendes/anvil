---
name: config
description: "Set up and change anvil's machine config: the ~/.anvil folder (or ANVIL_HOME) with your machine defaults and your own Library. Run once on a new machine, and again to change a default."
disable-model-invocation: true
triggers: [user]
---

# Anvil config

When a Claude feature this skill names is missing or unusable in your harness — no Skill tool, no multiple-choice tool, no parallel sub-agents, or a refused action — follow the fallback in [the capability map](../harnesses.md) (ADR 0007).

Create the machine config folder and keep its machine defaults. It configures the machine and never touches a project: `/anvil:setup-project` configures a project and reads these defaults as its recommended answers. The decisions are in ADR 0005.

User-only, because it writes to the user's home. The helper does the writing, so every run behaves the same: `scripts/machine.py`, relative to this installed SKILL.md (`skills/config/scripts/machine.py` of this plugin), not your cwd. Resolve its absolute path once as `<helper>`.

## Steps

1. State the root: `$ANVIL_HOME` when it is set, else `~/.anvil`. Say which, so the user knows where files will go.
2. Ask the machine defaults, one question each, leading with the recommended answer. Skip a question the user already answered, and ask nothing on a re-run unless the user wants a change:
   - **Isolation**: `worktree` (recommended) or `branch`. Working on the current branch is a one-run override, not a default.
   - **Per language**: for each language the user names, the design profiles (`ddd`, `hexagonal`, or the user's own) and the guidelines they usually pick. Only names that exist or that the user means to add.
3. Run the helper, once for the first run and once per answer:
   - `python3 -B <helper>`: creates the folder tree, a short `README.md` and a `config.yaml` with the defaults, each only when it is missing.
   - `python3 -B <helper> --isolation <worktree|branch>`.
   - `python3 -B <helper> --language <name> --design <a,b> --guideline <c,d>`: records that language's choices, replacing any earlier choices for it.
4. After every write, show the validation the helper prints (`validation: ok`, or each problem with its file and line). Problems in the Library are reported, not fixed: they are the user's files. Tell the user what changed and what did not.
5. **Draft an entry** when the user names a source (their `CLAUDE.md`, a document or a URL) to codify. Read only that source, never another project file. Pick the kind with the user:
   - `language`: a preset in `languages/`, rules in the `format.md` shape. A language with no shipped preset needs `extensions` in its front matter.
   - `design`: a style or a pattern in `design/` (`kind: style | pattern`, `applies-to: any` or a list of languages).
   - `guideline`: prose in `guidelines/` with the fixed sections `## Use` and `## Avoid`, and no rule ids or severities.

   Write the draft to a scratch file with front matter (`name`, `description` quoted, `applies-to`, and the kind's keys). From a URL, give the front matter `source: <url>` and make that URL the **Source** of every rule; always pass the URL as `--source` when the source is a URL (the helper refuses a URL `source` without it). Then show the draft: `python3 -B <helper-dir>/entry.py --kind <language|design|guideline> <draft> [--source <url>]` prints it and writes nothing. Only after the user says yes, run the same command with `--yes`. It validates the written entry with the same check as step 4 and removes it again when it fails; fix the draft and ask again. It never overwrites an existing entry.
6. **Duplicates in `CLAUDE.md`**: after codifying part of a `CLAUDE.md`, point out the text it now duplicates and offer to remove it. Show the exact diff and edit the file only after the user says yes. Declined or unanswered: leave the file alone.

## Rules

- Never overwrite or remove an existing entry. A second run on a finished folder changes nothing. A `config.yaml` with hand edits is left alone: say so, and tell the user to edit it by hand.
- Never write outside the root. Never read or write a project file, `CLAUDE.md` included, except a source the user named (read) and the duplicate removal the user confirmed from its diff (step 6).
- An `isolation` value other than `worktree` or `branch` is refused and nothing is written.
- Tests that touch the machine config set `ANVIL_HOME` and `HOME` to temporary folders; the eval sets only `ANVIL_HOME`, and its grader fails if the real `~/.anvil` changed. Never run them, or anything that writes, against the user's real folder without telling them first.
