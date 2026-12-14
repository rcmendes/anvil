---
title: Fix setup, boot and standards-review issues found by the trial runs
status: done
key: ISSUES-59
resolution: completed
type: task
priority: low
checkpoint:
  by: rodrigomendes
  at: 2026-12-11T16:36:48.482780Z
  progress: 'Implemented on ticket/issues-p95k3r and opened ready PR #22; two-axis code review clean'
  next: 'Review and merge PR #22, then run orbit done and remove the worktree'
repository: anvil
reporter: rodrigomendes
created_at: 2026-12-11T16:00:09.323214Z
updated_at: 2026-12-11T16:37:37.299262Z
resolved_at: 2026-12-11T16:37:29.428071Z
---

Found by two trial runs: the setup skill's Standards section in a scratch project (Kotlin and Go files, ports/ and adapters/ folders, no git remote), and standards-review on a real Rust repo (the Orbit repo, diff HEAD~15...HEAD, read-only).

1. Re-run rule in skills/setup/SKILL.md: "ask question G only when neither `standards` nor `design` exists". A project with only one of the two never gets asked about the other. Ask for whichever key is missing.
2. The design question reads as "none, ddd, hexagonal or a path" (pick one), but the key is a list such as `[ddd, hexagonal]`. Make it a multi-select in the wording.
3. Evidence for a recommendation: `domain/` matches ddd, `ports/` and `adapters/` match hexagonal. Say whether to recommend both.
4. Question B says "recommend from the remote", but with no remote there is nothing to lead with. Say what to recommend then.
5. skills/boot/SKILL.md names `skills/standards-review/presets/<language>.md`, which is relative to bedrock and not to the project being booted. Say where the user should look, or name it as shipped with bedrock.
6. A single context has one `verify` and one `standards` list, so a Go tool inside a Kotlin repo has nowhere to be verified separately. Decide whether to document the limit (use a monorepo layout with contexts) or support per-language entries.
7. skills/standards-review/SKILL.md says to stop when docs/agents/layout.md is missing. That blocks any repo that has not run setup, although format.md already defines the defaults (presets for the detected languages, no design profile). Fall back to those defaults and say so, instead of stopping.
8. presets/rust.md says rules about public items apply to library crates, but not how to treat a binary crate that also has a lib.rs. On the Orbit repo this produced noise (RS-13 in 4 places, RS-09 in 2 places) in a crate whose modules are all `pub mod` and which has no non_exhaustive or `# Errors` sections. Say when public-item rules apply.
9. Record the Orbit run in docs/verification/standards-review/: 34 files changed, 16 Rust files reviewed, 10 findings (0 hard, 10 judgement) in 6 ranked numbers; about half looked like noise (RS-13, RS-09, RS-10 on a serde config struct); three RS-01 findings looked like true breaches (stringly-typed Reason.kind at plan.rs:272, a refusal picked by message text at plan.rs:491, positional String pairs in CloseSweep at ops.rs:905). These were judged by the reviewing agent, not by a person, so a person should check them. Precision on a real repo is the open question; the planted runs only show detectability.

## Acceptance criteria
- [ ] Points 1 to 5 are fixed in setup and boot
- [ ] standards-review runs without layout.md using the format.md defaults and says it did (point 7)
- [ ] presets/rust.md states when public-item rules apply and a re-run on the Orbit repo no longer reports RS-13 and RS-09 there (point 8)
- [ ] The Orbit run is in the verification record, marked as agent-judged (point 9)
- [ ] Point 6 is documented as a limit or supported, with the choice recorded
- [ ] A scratch re-run of the setup trial shows the fixed behaviour