# Comments: issues-twexeb

<!-- orbit:comment {"author":"claude","created_at":"2026-12-11T13:17:11.949483Z"} -->
Grill decisions (ISSUES-39, Q1-Q18, all approved):
- Q1: separate skill /bedrock:standards-review; standards are plain repo files so code-review's Standards axis also finds them.
- Q2: presets Kotlin, TypeScript, Go, Rust, bedrock-owned, one file per language under skills/standards-review/presets/.
- Q3: rule format: stable id, one-sentence rule, why, severity hard|judgement. Custom files use the same shape; presets and custom combine by id.
- Q4/Q13: output is a structured list of all findings (rule id, file, quoted lines, severity, profile) and a ranked list with a recommended fix per finding. The skill never edits code.
- Q5: language detected from changed file extensions; each language's rules apply to its own files; skipped languages are listed.
- Q6: layout.md gets a `standards` key (per context, workspace fallback): language + source (preset or path); mode `extend` by default (same-id custom rule overrides), `replace` opt-in; no key = presets for detected languages.
- Q7: Go and Rust drafted from official guidance (Effective Go, Go Code Review Comments; Rust API Guidelines, Clippy), a source on every rule, owner reviews before shipping; rules tooling enforces (gofmt, go vet, rustfmt, clippy) are left out. Kotlin and TypeScript seeded from the owner's existing guidelines.
- Q8 (revised): scope = the change you are working on by default (branch vs default branch plus uncommitted); a ref or paths on request; the whole codebase only with explicit `all` (optionally narrowed to a context or folder), with a size warning first, the top ~30 ranked findings in the report and the full list in a file.
- Q9: design standards are a separate layer of design profiles (skills/standards-review/design/<profile>.md), same rule format, optional per-language examples.
- Q10: layout.md `design` key, per context with workspace fallback, one or more profiles or a custom path; no default; setup asks once, "none" allowed.
- Q11: ship `ddd` and `hexagonal`; anemic is a custom file until demanded.
- Q12: design rules default to judgement; hard only where an import or dependency check proves it.
- Q14: ranking = severity, then spread (places broken), then cost to fix; reason shown; advisory.
- Q15: approving a finding files a ticket through the tracker adapter; rejected ones can be recorded; the skill never edits code.
- Q16: setup gets one Standards section: languages (detected, presets accepted by default), design profile (recommended only on evidence), custom paths; writes the keys to layout.md; boot checks the paths.
- Q17 (revised): after review, one batched question for rejections: "not now" (default), "remember here" (entry in docs/agents/standards-decisions.md with reason), "never for this rule" (override in the custom standards file).
- Q18: verify on scratch repos per language and design profile with planted violations; PR lists found, missed and untried; untested presets marked in the README.
Glossary terms (Standards file, Rule, Preset, Design profile, Finding) and ADR 0003 are in the PR for this issue.
<!-- /orbit:comment -->

<!-- orbit:comment {"author":"claude","created_at":"2026-12-11T13:19:19.368655Z"} -->
Q7 amended: Kotlin and TypeScript presets are also drafted from official documentation, with a source on every rule, like Go and Rust. They are no longer seeded from the owner's private guidelines. TypeScript has no official style guide, so its preset is thinner and cites the Handbook, TSConfig reference and typescript-eslint docs. Design-level rules live in the ddd and hexagonal profiles, with community patterns labelled.
<!-- /orbit:comment -->

<!-- orbit:comment {"author":"claude","created_at":"2026-12-11T14:42:19.646126Z"} -->
Merged via PR 21.
<!-- /orbit:comment -->
