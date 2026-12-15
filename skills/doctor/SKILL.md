---
name: doctor
description: "Diagnose a anvil project and the machine config without changing anything: layout.md and its sibling files, the workspace and glossary maps, tracker adapter copies, Board members, .gitignore, and the presets, design profiles and guidelines the project names. Use to check setup health, or when boot or setup-project needs a diagnosis."
---

# Doctor

When a Claude feature this skill names is missing or unusable in your harness — no Skill tool, no multiple-choice tool, no parallel sub-agents, or a refused action — follow the fallback in [the capability map](../harnesses.md) (ADR 0007).

Report what is wrong with a anvil project and with the machine config, and where. It changes no file in either scope; fixes stay with `/anvil:setup-project` (the project) and `/anvil:config` (the machine), per ADR 0006. Model-invocable on purpose: `boot` calls it, and a user-only skill is refused when another skill calls it (ADR 0004).

## Steps

1. Resolve the helper once: `scripts/doctor.py`, relative to this installed SKILL.md (`skills/doctor/scripts/doctor.py` of this plugin), not your cwd, which is the user's project. Call it `<doctor>`.
2. Run `python3 -B <doctor> --root <folder holding docs/agents/> --scope <scope>` from anywhere. `-B` keeps bytecode out of the plugin folder. Without `--root` it uses the current folder.
   - `--scope project`: the project checks below.
   - `--scope machine`: the helper's validation of the machine config (`../config/scripts/resolve.py --check`): front matter, required sections, ids and `applies-to` of every Library file.
   - no `--scope`: both. Run both unless the caller asked for one.
3. Report its output as given, grouped by scope. A line `path:line: message` is a problem and names its file; `note:` lines are not problems. Exit 1 means at least one problem. Do not fix anything and do not reword a finding into advice to edit a file by hand: name the owner (`/anvil:setup-project` or `/anvil:config`) and let the user choose.
4. MODEL step: the script cannot know which harness it runs in, so this check is yours. List each of Pocock's skills — `grilling`, `tdd`, `domain-modeling`, `code-review` — that this harness has not made available to you, and report each as a `note:` line naming the skill and where it is installed from. A missing Pocock skill is not a problem and never changes the exit status.

## What the project scope checks

- `docs/agents/layout.md` exists; `topology` and `isolation` have valid values; `domain.md` and `issue-tracker.md` exist. Keys are defined in `../config/library/format.md` and `/anvil:setup-project`.
- A `multi-repo` or `monorepo` layout has `contexts`; each `multi-repo` repo path exists and has `.git`.
- `.agents/workspace.yaml` (`multi-repo`) and `GLOSSARY-MAP.md` (`multi-repo`, `monorepo`) exist and agree with `layout.md`: the same contexts by name, the same paths, the same glossary and ADR paths.
- Each `standards` source path and `design` path exists; each language has a preset (shipped or in the Library) or `extensions`; each design profile name is shipped or in the Library.
- `isolation: worktree`: every repo's `.gitignore` ignores `.worktrees/`.
- `issue-tracker.md` and `work-tracking.md` still match the adapters anvil ships, section by section; the helper names the sections that differ or are missing. Project settings before the adapter are not compared; a tracker with no shipped adapter (`other`, or an unknown one) is not compared.
- With `work-tracking.md`: every repo is a member of the Orbit Board (`orbit repo list --json`).

## Notes, not problems

A missing glossary or ADR folder, a missing machine config, a guideline or other Library entry that is not on this machine (a teammate, CI, a cloud session), a Pocock skill the harness has not loaded, and a missing `verify`, `standards` or `design` key. A note never makes the run fail.
