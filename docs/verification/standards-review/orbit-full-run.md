# standards-review: full run on Orbit (verification of ISSUES-59)

Run by an independent session, read-only: nothing in the Orbit repo was edited, no tickets filed, no approval questions answered. The run stops at the ranked report (skill step 4). The findings below are the reviewer's own reading; no person has judged them yet.

## Scope

- Skill: `skills/standards-review/SKILL.md` with `format.md` and `presets/rust.md` (25 rules, RS-01..RS-25), as at Anvil `main`.
- Change range: `a570dac4c4a66739d22a675fba22897682ad7592...d33b4294c6813e7d70cd6da635ffd0bc69c9e393`. Reviewed at `d33b429`, not at the working-tree HEAD (`c6aabb4`), so every line number refers to that commit.
- 34 files changed, of which 16 are Rust and all 16 were reviewed. Lock files skipped: 1 (`Cargo.lock`).
- Per the skill, only lines the change adds or modifies were judged.
- **`docs/agents/layout.md` is missing in this repo, so the fallback applied**: one context at the repo root, the preset of every detected language, no design profile.
- Not read: `docs/agents/standards-decisions.md` does not exist, so 0 findings were removed as remembered rejections. `GLOSSARY.md` exists at the root and was used for terms. `issue-tracker.md` is irrelevant here (no tickets).
- Method: inline review, not sub-agents (the skill allows it for a group this size, and this session is itself a delegated run). The 16 files were read as diffs plus the surrounding code at `d33b429`.

## Languages and profiles

- Applied: rust preset (all rules not `off`; none were).
- Skipped, no preset: JavaScript (`src/board_view/assets/app.js`, 196 changed lines). The typescript preset covers only `.ts`/`.tsx`. CSS, HTML, Markdown, TOML and YAML are not languages in the format.
- Design profiles: none (no `design` key).

## Files reviewed (16 Rust)

src: `board.rs`, `board_view/mod.rs`, `board_view/plan.rs`, `commands/batch.rs`, `commands/init.rs`, `commands/query.rs`, `help.rs`, `mutation.rs`, `ops.rs`, `policy.rs`, `setup.rs`.
tests: `tests/board_view.rs`, `tests/discovery.rs`, `tests/policy.rs`, `tests/setup.rs`, `tests/setup_conformance.rs`.

Tests are exempt from RS-08 by its own text. They were read for the other rules and gave nothing.

## Result

**4 findings, all judgement, 0 hard.** Reviewer's confidence: 2 real, 1 borderline, 1 leaning noise (see Noise).

### Ranked list

| # | Severity | Rule(s) | Where | Reason |
|---|---|---|---|---|
| 1 | judgement | RS-01, RS-04 | `src/board_view/plan.rs:272-274` (`Reason.kind`), compared at `plan.rs:356` | `kind: &'static str` holds a closed set (`blocked`/`waiting`/`needs_human`, listed only in a doc comment); any other string is constructible and the match at 356 is by string. |
| 2 | judgement | RS-01 | `src/ops.rs:902-910` (`CloseSweep.closed`, `.suggested`) | `Vec<(String, String)>` of (parent, trigger): two issue ids of the same primitive type in a positional tuple; a swap compiles, and both consumers destructure `(parent, trigger)` by position (`commands/batch.rs` `sweep`, `mutation.rs` `persist_close_sweep`). |
| 3 | judgement | RS-02 | `src/setup.rs:239-248` (`FilePlan.link`), switched on at `setup.rs:2719` | `Option<PathBuf>` decides between "write a file" and "create a symlink" (`Action::Created if file.link.is_some()`), and `content` doubles as the copy fallback; the choice is not named by the type. |
| 4 | judgement | RS-03 | `src/setup.rs:239` (`FilePlan`, 12 struct-literal sites) | The new `link` field forced `link: None` into 10 unrelated literals; one constructor or builder would have kept the change to one site. |

Ordering: severity is equal; spread puts #1 (type plus its use sites) first; then cost (#2 is a one-struct fix); #3 and #4 are cheapest-to-argue-against and come last.

Recommended fixes (what, not a patch):

1. Replace `kind: &'static str` with a `ReasonKind` enum (`Blocked`, `Waiting`, `NeedsHuman`), serialised as the same snake_case strings so the page does not change; compare variants at 356.
2. Replace the tuple with a small struct (`parent`, `trigger`) so the fields are named. A full id newtype is out of scope: issue ids are plain `String` across the whole codebase.
3. Give the planned file an explicit shape (for example an `Action` variant or a `Content::{Text, SkillLink{target, fallback}}`) instead of probing an `Option`.
4. Add `FilePlan::new(...)` (or a helper for the common `link: None` case) so the next field touches one place.

### Structured list (quoted lines)

- RS-01, RS-04 · `src/board_view/plan.rs:272-274` · judgement · rust preset
  `pub struct Reason {` / `/// \`blocked\`, \`waiting\` or \`needs_human\`.` / `pub kind: &'static str,`
  Use site: `plan.rs:356` `.any(|r| r.kind == "blocked")`.
- RS-01 · `src/ops.rs:902-910` · judgement · rust preset
  `pub closed: Vec<(String, String)>,` and `pub suggested: Vec<(String, String)>,`
- RS-02 · `src/setup.rs:247` and `:2719` · judgement · rust preset
  `link: Option<PathBuf>,` and `Action::Created if file.link.is_some() => {`
- RS-03 · `src/setup.rs:239` · judgement · rust preset
  `struct FilePlan {` with `link: None,` added at 10 existing literals.

## Questions asked of this run

**RS-13, RS-09, RS-10: none appeared.** Not one finding under any public-item rule (RS-09, RS-10, RS-11, RS-12, RS-13, RS-15, RS-16 all absent). Reason: `src/lib.rs` is an internal library target inside the bin package `orbit-tracker` (`[[bin]] orbit`, auto-detected `lib.rs`; its `pub mod` list is used by the package's own binary and by `tests/*.rs` as `orbit_tracker::...`). Evidence it is not a downstream-facing crate: releases are cargo-dist binaries and an npm wrapper (README, `docs/RELEASING.md`, `.github/workflows/publish-npm.yml`); no `cargo publish` or crates.io mention anywhere; no other crate depends on it. Caveat, stated as the clarified rule asks: `Cargo.toml` has no `publish = false`, so non-publication is inferred from the release process, not declared. A maintainer who does publish to crates.io would reopen these rules.

**The three earlier RS-01 candidates:**

- `src/board_view/plan.rs:272` (`Reason.kind` stringly typed): **reappears**, as finding #1. It is now filed under RS-01 and RS-04 together, because "closed set held as a string" fits RS-04 (invalid value constructible) as well as it fits RS-01.
- `src/ops.rs:905` (`CloseSweep` String pairs): **reappears**, as finding #2 (lines 902-910 cover both fields).
- `src/board_view/plan.rs:491` (refusal chosen by message text): **does not appear as a finding.** The line, `refusals.iter().find(|r| !r.starts_with("No transition"))`, is a branch on message text, but RS-01 is about a value with its own meaning travelling as a bare primitive, and no preset rule covers "control flow on message text". The same test was in the removed lines of the old code, so the change did not introduce it. Reporting it under RS-01 would be a stretch; it is a noise candidate that the clarified wording does not generate.

## Noise: what I believe is noise, and why

- **#4 (RS-03 on `FilePlan`) leans noise.** RS-03 is about types whose constructors take long argument lists or many optional settings. `FilePlan` is a private plain-data struct, and the real cost (12 literals) is a maintenance annoyance, not a misuse hazard. I kept it because the rule text can be read to cover it.
- **#3 (RS-02 on `FilePlan.link`) is borderline.** The rule names `bool` and `Option` arguments to functions; this is a field, not an argument, and the file-vs-symlink switch is local to `apply_plan`. Defensible, low value.
- **#2 (RS-01 on `CloseSweep`) is real but small.** Two fields, two consumers. The rule is met only by a named struct, not by the newtype the rule literally asks for.
- **#1 is the one I would act on.** It has a real failure mode (a typo in `"blocked"` at 356 compiles and silently changes behaviour).
- **Things I considered and did not report, so a person can check I was not too strict:**
  - `src/ops.rs` `close_parent` returns `Result<(), String>` (RS-05 wants `Error` on public fns; it is private). Not a finding.
  - Bare `false` arguments to `task.complete(...)`/`task.cancel(...)` in `close_parent`: the multi-bool signatures are old; the change only calls them. Not a finding.
  - `visible_board_anchor(requested, explicit_target: bool)` in `commands/init.rs:658`: a single bool, and RS-02 targets several. Not a finding.
  - Every non-test `unwrap`/`expect`/`unreachable!` in these files (`setup.rs` 208, 1594, 1661, 3083; `query.rs` 204, 350, 640; `policy.rs` 549, 761; `init.rs` 1041) is on lines this change did not add or modify, so RS-08 is out of scope for the range. Run `all` to see them.
  - `ClosePolicy` has `pub` fields with a normalising invariant (`policy.rs:88,91`); the invariant is enforced where the board is loaded and the type is internal. Not a finding.
  - Observations with no matching preset rule, so not findings: the `[policy.close]` message text is duplicated between `mutation.rs::persist_close_sweep` and `commands/batch.rs::sweep`.

## Comparison with the earlier run (as reported to this session)

The earlier trial produced about half noise findings, including RS-13, RS-09 and RS-10. In this run none of those three appeared, and the total is 4 findings with 2 believed real, 1 borderline and 1 leaning noise (roughly 25-50% noise, depending on how #3 is judged). The public-item rules produced nothing, which is the intended effect of the clarified `rust.md`. Two of the three old RS-01 candidates remain; the third does not.

## Limits of this verification

- One reviewer, one pass, inline; the findings are model judgement and no person has labelled them. The "noise" calls above are mine.
- Review was restricted to the added/modified lines (change scope); whole-file spread was not measured.
- JavaScript (`app.js`) was not reviewed: no preset exists.
- Compiler, rustfmt and clippy were not run (the preset excludes what they enforce).
