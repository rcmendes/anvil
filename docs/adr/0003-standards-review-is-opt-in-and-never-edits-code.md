---
status: accepted; where the presets live and who owns `format.md` are superseded by ADR 0005
---

# Standards review ranks findings, the user decides, and design profiles are opt-in

`/bedrock:standards-review` reviews code against per-language standards files and, if the project opted in, design profiles. It produces a structured list of findings and a ranked list with a recommended fix for each. The user approves or rejects each finding. An approved finding becomes a ticket through the tracker adapter; the skill never edits code. The project's choices live in two `layout.md` keys, `standards` and `design`.

Design profiles are separate from language files and have no default. Language rules hold for every project in that language, but a design stance (a rich or anemic model, ports and adapters or not) is a project decision, and applying one by default produces constant noise for projects that chose otherwise. `setup` asks once and "none" is a valid answer.

Consequences:

- Scope: the default is the change being worked on; a ref or paths on request; the whole codebase only when asked with `all`, with a size warning first and a capped report whose full list goes to a file.
- Ranking: severity first (hard above judgement), then how many places break the rule, then how cheap the fix looks. Advisory; the user can reorder.
- Sub-agents: a review of about 10 files or fewer, or one run inside a sub-agent, is done inline instead of through sub-agents.
- Rejections are never stored silently. After review the skill asks once, and each rejection is "not now", "remember here" (an entry in `docs/agents/standards-decisions.md` with the reason), or "never for this rule" (an override in the project's custom standards file).
- Preset languages are Kotlin, TypeScript, Go and Rust, each drafted from the language's official documentation with a source on every rule and reviewed by the owner before shipping. TypeScript has no official style guide, so its preset is thinner. Design profiles: `ddd` and `hexagonal`. A rule that standard tooling already enforces is left out.
- Presets and profiles that were never run on a planted case are marked untested in the README.

Considered and rejected: extending Pocock's `code-review` (not ours to edit); letting approval apply fixes directly (turns a review into a refactoring tool); one default design profile for everyone; recording rejections automatically.
