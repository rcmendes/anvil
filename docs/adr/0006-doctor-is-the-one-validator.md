---
status: proposed
---

# `doctor` is the one validator; `setup-project` and `config` fix

Validation of bedrock's configuration was spread over four places. `boot` compared `layout.md`, `workspace.yaml` and `GLOSSARY-MAP.md` and checked that standards files exist. `setup-project`'s re-run checked for stale tracker adapter copies, repos missing from the Orbit Board, and `.worktrees/` missing from `.gitignore`. `config` was to validate the Library. `standards-review` listed missing files. We decided that a new read-only skill, `/bedrock:doctor`, is the only place that says what is valid, in two scopes: the project (`layout.md` and its sibling files, adapters, Board, `.gitignore`) and the machine (`config.yaml` and the Library: front matter, required sections, ids, `applies-to`).

Decisions:

- `doctor` diagnoses and never writes. Fixes stay with the skill that owns the file: `setup-project` for the project, `config` for the machine.
- `boot` runs doctor's project checks instead of its own, `config` runs the machine checks after it writes, and `setup-project`'s re-run takes its findings from doctor. No other skill keeps its own validation rules.
- `doctor` is model-invocable, because `boot` invokes it and a user-only skill is refused when another skill calls it (ADR 0004). It is read-only, so letting the model start it carries no risk.
- A missing machine config is a note, not an error: machine config is optional (ADR 0005).
- The machine checks include Library overrides whose target id no longer exists in the shipped preset. Such an override would silently stop replacing or disabling the rule it was written for.

Considered and rejected: adding the machine checks to `boot` (it would keep validation spread out, and `boot`'s name does not say "health check"); a `doctor` that also fixes (it would duplicate `setup-project` and `config`, and a diagnosis tool that writes is no longer safe to run anytime).
