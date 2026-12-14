---
name: config
description: "Set up and change bedrock's machine config: the ~/.bedrock folder (or BEDROCK_HOME) with your machine defaults and your own Library. Run once on a new machine, and again to change a default."
disable-model-invocation: true
---

# Bedrock config

Create the machine config folder and keep its machine defaults. It configures the machine and never touches a project: `/bedrock:setup-project` configures a project and reads these defaults as its recommended answers. The decisions are in ADR 0005.

User-only, because it writes to the user's home. The helper does the writing, so every run behaves the same: `scripts/machine.py`, relative to this installed SKILL.md (`skills/config/scripts/machine.py` of this plugin), not your cwd. Resolve its absolute path once as `<helper>`.

## Steps

1. State the root: `$BEDROCK_HOME` when it is set, else `~/.bedrock`. Say which, so the user knows where files will go.
2. Ask the machine defaults, one question each, leading with the recommended answer. Skip a question the user already answered, and ask nothing on a re-run unless the user wants a change:
   - **Isolation**: `worktree` (recommended) or `branch`. Working on the current branch is a one-run override, not a default.
   - **Per language**: for each language the user names, the design profiles (`ddd`, `hexagonal`, or the user's own) and the guidelines they usually pick. Only names that exist or that the user means to add.
3. Run the helper, once for the first run and once per answer:
   - `python3 -B <helper>`: creates the folder tree, a short `README.md` and a `config.yaml` with the defaults, each only when it is missing.
   - `python3 -B <helper> --isolation <worktree|branch>`.
   - `python3 -B <helper> --language <name> --design <a,b> --guideline <c,d>`: records that language's choices, replacing any earlier choices for it.
4. After every write, show the validation the helper prints (`validation: ok`, or each problem with its file and line). Problems in the Library are reported, not fixed: they are the user's files. Tell the user what changed and what did not.
5. When the user wants their own entries in the Library, say that adding one is not built into this skill yet and the guide is `docs/config.md`. Do not write a Library entry here.

## Rules

- Never overwrite or remove an existing entry. A second run on a finished folder changes nothing. A `config.yaml` with hand edits is left alone: say so, and tell the user to edit it by hand.
- Never write outside the root. Never read or write a project file, `CLAUDE.md` included.
- An `isolation` value other than `worktree` or `branch` is refused and nothing is written.
- Tests that touch the machine config set `BEDROCK_HOME` and `HOME` to temporary folders; the eval sets only `BEDROCK_HOME`, and its grader fails if the real `~/.bedrock` changed. Never run them, or anything that writes, against the user's real folder without telling them first.
