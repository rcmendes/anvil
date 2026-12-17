# Contributing

Anvil is a set of prose skills (`skills/<name>/SKILL.md`). Write them as [CODING_STANDARDS.md](CODING_STANDARDS.md) says.

## Flow

1. Pick or file an issue with `orbit` (`orbit ready`, `orbit add "title"`). Never edit the files under `issues/` by hand.
2. Claim it in its own worktree: `orbit claim <key> --by <you> --worktree`. Work only in `.worktrees/<id>`, on the branch `ticket/<id>` it creates.
3. Make the change. Keep one issue per branch.
4. Review it with `code-review` against `main` before you open the PR.
5. Commit, push the branch, and open a PR to `main` whose body ends with `Closes <key>`.
6. After the PR merges, run `orbit done <key> --by <you> --comment "Merged via PR <n>."` and remove the worktree with `git worktree remove .worktrees/<id>`.

## Model invocation

`disable-model-invocation: true` makes a skill user-only: the model cannot start it with the Skill tool. Set it on skills that write or publish (`specify`, `decompose`, `implement`, `ship`, `setup-project`, `standards-review`, `ask`, `shape`, `retro`, `config`, `walkthrough`). A skill that another anvil skill invokes with the Skill tool (`boot`, called by `grill`; `doctor`, called by `boot`) must not set it, or the caller breaks silently.

## Verifying a skill change

A skill that bundles a helper keeps its stdlib tests under `tests/`; run them from the skill folder (`python3 -m unittest tests.<name> -v`). For walkthrough, that is `python3 -m unittest tests.test_walkthrough -v` from `skills/walkthrough`; the tests exercise scratch Git repositories, source/excerpt validation, mocked GitHub collection and safe rendering/export, but do not replace a live skill run. Beyond that, a skill change is checked in three steps:

- Load your checkout with `claude --plugin-dir <path-to-your-worktree>` and run the skill on a scratch project.
- Confirm the behaviour the issue's acceptance criteria describe, and say in the PR what you ran and what you did not.
- If the change touches where files are written (glossary, ADRs, specs, tickets), check the output paths against `layout.md` and `GLOSSARY-MAP.md`.

Record anything a skill depends on but you could not test (a tracker you have no access to, for example) in the README's status section, so it stays untested on paper too.

## Commits and PRs

- One line subject, with the issue key in brackets at the end, e.g. `grill: check code on demand (ISSUES-36)`.
- The PR body says what changed and why, and how it was verified.
- Adapted skills keep their `Adapted from ...` line and licence.
