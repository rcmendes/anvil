# standards-review on teramigo-api, run 2 (trim wording: drop only `high` noise confidence)

Run inline (no sub-agents), read-only, stopped at the report: no approval questions, no tickets, no decisions or standards files written. Skill: uncommitted working-tree `SKILL.md` with `format.md` and `presets/rust.md`.

## Report header

- **Scope**: ref `HEAD~3...HEAD` (HEAD `ef0f9f9`), working tree clean. 23 files changed; 3 skipped as not code in a reviewed language (`docs/errors.md`, the `.sql` migration, `openapi.yaml`); **20 Rust files reviewed**. None generated or vendored.
- **`layout.md`**: missing (`docs/agents/` holds only `issue-tracker.md` and `triage-labels.md`). Fallback used: one context at the repo root, Rust preset, no design profile. `/anvil:setup-project` has not run. No `GLOSSARY.md` at the root, so findings use the code's own terms (Encounter, Appointment, Practitioner).
- **Languages and profiles applied**: Rust preset (RS-01..RS-25). No design profile. **Languages skipped**: none (no other language in scope).
- **Decisions file**: absent, 0 findings removed.
- **Public-item rules per crate** (workspace `members = ["crates/*"]`, `publish = false`, so "public" means downstream crates of the workspace):
  - `scheduling` (used by `financial`, `onboarding`, `search`, `app`), `practitioners` (used by `catalog`, `financial`, `onboarding`, `search`, `terminology`, `app`), `platform` (used by almost every crate): public-item rules **apply**.
  - `publicpage` (lib used only by the `app` package): applies in principle; the change there is two match arms, no public-item finding.
  - `app`: only integration tests changed; public-item rules do not apply.
- **Trimmed as noise: 4.** RS-17 `crates/practitioners/src/domain/profile.rs` `Profession::of`/`kind` (a validated three-input constructor and a wire-name getter, not a conversion between two types); RS-08 `crates/app/tests/*.rs` and `domain/tests.rs` (`unwrap`/`expect` in tests, which the rule exempts); RS-02 `crates/app/tests/encounter_auto_close.rs` `ended_slot(.., confirm: bool, ..)` (one `bool` on a private test helper, the rule is about several flags in an API); RS-03 `crates/scheduling/src/application/appointment_service.rs` `close_encounter` (7 parameters on a free function, not a constructor of a complex value; the workspace also allows `too_many_arguments`).

## Structured list (8 numbers, 11 rows)

| Rule | File | Lines | Quoted lines | Sev | Profile |
|---|---|---|---|---|---|
| RS-05 | crates/scheduling/src/domain/encounter.rs | `confirm` signature, ~L38 | `pub fn confirm(self, start: Instant, end: Instant, now: Instant) -> Result<Self, SchedulingError> {` (type at `domain/error.rs:2-3`: `#[derive(Debug, Clone, Copy, PartialEq, Eq)] pub enum SchedulingError`, no `Error`/`Display` impl) | hard | rust |
| RS-05 | crates/practitioners/src/domain/profile.rs | `Profession::of`, ~L233-250 | `pub fn of(kind: &str, other: Option<&str>, council: Option<&CouncilInput>) -> Result<Self, ProfileError> {` (type at `profile.rs:6-7`: `#[derive(Debug, Clone, Copy, PartialEq, Eq)] pub enum ProfileError`, no `Error` impl) | hard | rust |
| RS-13 | crates/practitioners/src/domain/profile.rs | ~L217-225 | `pub enum Profession { ... Nutritionist(CouncilRegistration), ...` (new variant; `publicpage` had to add an arm) | judgement | rust |
| RS-13 | crates/scheduling/src/domain/error.rs | ~L38-41 | `/// Confirming outside start <= now < end.` `EncounterNotRunning,` (new variant on `pub enum SchedulingError`; `scheduling/adapter/web.rs` had to add an arm) | judgement | rust |
| RS-13 | crates/platform/src/error_code.rs | L169 | `EncounterNotRunning => ("encounter_not_running", 409, ...)` (new variant of the pub `ErrorCode`, macro-generated) | judgement | rust |
| RS-13 | crates/scheduling/src/domain/encounter.rs | ~L11-20 | `pub struct Encounter { pub id: .., ... pub confirmed_at: Option<Instant>,` (new pub field; the struct literal in `domain/tests.rs` had to change) | judgement | rust |
| RS-09 | crates/scheduling/src/domain/encounter.rs | ~L37-51 | `/// Confirms an open Encounter during its Appointment's slot ... Idempotent` `pub fn confirm(..) -> Result<..>` (no `# Errors`) | judgement | rust |
| RS-09 | crates/scheduling/src/application/ports.rs | ~L188 and ~L294-300 | `/// The Practitioner's claim that the running Encounter is happening. Idempotent.` `async fn confirm_encounter(..) -> Outcome<..>`; `async fn confirmed_ended_encounters(..) -> anyhow::Result<..>`; `async fn practitioners_with_confirmed_ended_encounters(..)` (no `# Errors`) | judgement | rust |
| RS-09 | crates/practitioners/src/domain/profile.rs | ~L233 | `pub fn of(..) -> Result<Self, ProfileError>` (doc-less public fallible fn, lines modified; no `# Errors`) | judgement | rust |
| RS-01 | crates/scheduling/src/domain/encounter.rs | ~L38 | `pub fn confirm(self, start: Instant, end: Instant, now: Instant)` | judgement | rust |
| RS-01 | crates/scheduling/src/domain/encounter.rs | ~L92-100 | `opened_at: Instant, closed_at: Option<Instant>, confirmed_at: Option<Instant>,` (in `from_persisted`) | judgement | rust |
| RS-10 | crates/scheduling/src/domain/encounter.rs | ~L19-20 | `/// The Practitioner's claim that it is happening; set only while the Appointment's slot runs.` `pub confirmed_at: Option<Instant>,` | judgement | rust |
| RS-04 | crates/scheduling/src/domain/encounter.rs | ~L19-20 | same lines; the "only while the slot runs" invariant holds only through `confirm`, a struct literal sets any value | judgement | rust |
| RS-12 | crates/scheduling/src/application/ports.rs | ~L188, ~L294-300 | new methods on `pub trait EncounterUseCases: Send + Sync` and `pub trait AgendaRepository: Send + Sync` | judgement | rust |
| RS-01 | crates/app/tests/encounter_auto_close.rs; crates/publicpage/src/lib.rs | L11 (`ended_slot`), ~L168-176 | `async fn ended_slot(t: &TestApp, token: &str, customer: &str, service: &str, confirm: bool, hours: u8)`; `fn portuguese(label: &str) -> &'static [&'static str] { match label { ... "Nutritionist" => &["Nutricionista"],` | judgement | rust |
| RS-03 | crates/scheduling/src/domain/encounter.rs | ~L91-99 | `pub fn from_persisted(id, appointment_id, outcome, opened_at, closed_at, confirmed_at)` (6 positional arguments, one added by this change) | judgement | rust |

## Ranked list

Noise confidence (low / fair / high) is per finding. High findings were dropped (see "Trimmed as noise" above); everything below is `low` or `fair`.

1. **RS-05, `SchedulingError` and `ProfileError` do not implement `std::error::Error`** (hard; noise confidence **low**). Ranks first because it is the only `hard` finding. The change adds a new public fallible function, `Encounter::confirm`, whose `Err` type is `SchedulingError`; `Profession::of` has the same shape with `ProfileError`. Neither type has an `Error` or `Display` impl (only the derives above); the crate wraps them in `Failure`/`ErrorCode` instead. Recommended fix: implement `Display` and `std::error::Error` for both enums (or derive with `thiserror`, already a dependency of `scheduling` and `platform`). Wire texts stay in `ErrorCode`.
2. **RS-13, exhaustive public enums/struct grew again** (noise **fair** on all four: the closed shape is arguably deliberate, since the compile error is what forced `publicpage` and `web.rs` to be updated). Spread 4 places in 3 crates, one cheap fix. `Profession` gained `Nutritionist`, `SchedulingError` gained `EncounterNotRunning`, `ErrorCode` gained `EncounterNotRunning`, `Encounter` (pub fields) gained `confirmed_at`. Recommended fix: mark them `#[non_exhaustive]` and give downstream matches a wildcard arm, or record per type that its shape is final.
3. **RS-09, public fallible functions without `# Errors`** (noise **fair**: the crate has no `# Errors` section anywhere, so it is a convention gap, not a slip in this change). Spread 5 places: `Encounter::confirm`, `EncounterUseCases::confirm_encounter`, `AgendaRepository::{confirmed_ended_encounters, practitioners_with_confirmed_ended_encounters}`, `Profession::of`. Recommended fix: add an `# Errors` line to each saying when it fails (`EncounterNotOpen`, `EncounterNotRunning` for `confirm`).
4. **RS-01, `Encounter::confirm(self, start, end, now)` and `from_persisted(.., opened_at, closed_at, confirmed_at)`** (noise: `confirm` **low**, `from_persisted` **fair**). `confirm` takes three same-typed `Instant` arguments (`start`, `end`, `now`) where a swap compiles and silently flips the slot check; the call site passes `snapshot.start, snapshot.end, now` positionally. Recommended fix: take a small `Slot { start, end }` value (or the Appointment's `snapshot()`) plus `now`, and keep `from_persisted`'s instants named by the row.
5. **RS-10 and RS-04, `Encounter.confirmed_at` is a public field with an invariant** (noise **fair** for both: the struct already has public fields; this change adds one more in the same style). The doc says it is "set only while the Appointment's slot runs", yet any caller can set it. Recommended fix: make the fields private with getters, keep `confirm`/`undo`/`from_persisted` as the only writers.
6. **RS-12, `EncounterUseCases` and `AgendaRepository` are unsealed and just grew methods** (noise **fair**: they are internal ports, only `PgAgenda` and `EncounterService` implement them, and the workspace is unpublished). Recommended fix: if no crate outside `scheduling` should implement them, seal them; otherwise state in the docs that adding methods is a workspace-wide change.
7. **RS-01, stringly profession label and test-helper ids** (noise **fair** on both). `portuguese(label: &str)` keys a lookup on the English display label (the code carries a `ponytail:` note about it); `ended_slot(t, token, customer, service, ..)` takes `customer` and `service` ids as `&str`, swappable. Recommended fix: key the lookup on `Profession::kind()` or a small enum; give the test helpers typed ids only if the helper set grows.
8. **RS-03, `Encounter::from_persisted` has six positional arguments** (noise **fair**: it is a row-hydration constructor, not a user-facing one). Recommended fix: have `EncounterRow::into_domain` build through a struct of the persisted fields if it grows again; leave as is otherwise.

## Considered and not reported

- RS-07/RS-08 in non-test code: no `unwrap`/`expect`/`panic!` on touched lines; `close_confirmed_ended` handles the missing Encounter with a warn and `continue`.
- RS-14, RS-15, RS-16, RS-18, RS-19, RS-22..RS-25: no hit (no new type with generics bounds, new types, getters, free constructors, out-parameters, `Deref`, `unsafe`, `Drop`). The new public `Encounter` code reuses an existing type, which already derives `Debug, Clone, Copy, PartialEq, Eq`.
- RS-06 error text: `ErrorCode::EncounterNotRunning` message "this appointment is not running now" is short, lowercase and unpunctuated.
- RS-20: `close_encounter(.., appointment: Appointment, open: Encounter, ..)` takes by value and consumes both (`with_encounter`, `close`); `confirm(self, ..)` consumes `self`. Fine.
- RS-21: `scopes(rows: Vec<(Uuid, Uuid)>)` is private and not on a changed line.
- RS-11: the new port methods return `Vec<Appointment>`/`Vec<TenantScope>`, owned domain types, no adapter types.
- `publicpage` `Nutritionist` arms: the crate is consumed only by `app`; no public-item rule breaks on those lines.
- RS-13 on `AppointmentWithEncounterRow`/`EncounterRow`/`EncounterDto` (`pub(crate)` or private, private fields): not public.
- RS-02 on `change_coverage(.., None, false)` in `domain/tests.rs`: pre-existing, not on a line this change adds.
- SQL, `openapi.yaml`, `docs/errors.md`: not reviewed (no language rules).
- Tests in `crates/app/tests/*`, `domain/tests.rs`: read in full; only the RS-01/RS-02 test-helper notes above.

## Comparison with run 1 (`teramigo-api-run.md`, read only after the report above was written)

**Is `Encounter::confirm(self, start, end, now)` (RS-01) kept? Yes.** It is ranked number 4 with noise confidence `low`; run 1 had trimmed it as `low`, which under the new wording (drop only `high`) no longer happens.

Kept now, trimmed in run 1 (the six it had dropped):
- RS-01 `confirm` (above), kept.
- RS-13 on `Profession`, `SchedulingError` and `Encounter`, kept, now as one number with `ErrorCode` added (rank 2, `fair`).
- RS-12 on the new port methods, kept (rank 6, `fair`).
- RS-02 on the test helper's single `bool`: still trimmed, now as `high`, same reason as run 1.

Same in both runs: RS-05 hard on `SchedulingError` (rank 1 both times; run 2 also names `ProfileError` via `Profession::of`), RS-09 on `confirm` and `confirm_encounter` (run 2 adds the two new `AgendaRepository` methods and `Profession::of`), RS-10 + RS-04 on the public `confirmed_at` field. No rank-order change among these.

New in run 2 only: RS-01 on `from_persisted`'s three instants and on `ended_slot`/`portuguese` (run 1 listed the test-helper ids under "not reported"), and RS-03 on `from_persisted`'s six arguments (`fair`, weak). Trimmed in run 2 only: RS-17 on `Profession::of`, RS-08 in tests, RS-03 on `close_encounter` (run 1 put the last one under "considered").

**Did anything real get trimmed in run 2? No.** The four trimmed items are rules aimed at other code (a conversion rule on a multi-input constructor, an exemption for tests, a single-`bool` test helper, a constructor rule on a free function).

**Something run 2 missed that run 1 found:** the doc comment `/// The Appointments joined with their Encounter; ...` in `crates/scheduling/src/adapter/db/agenda.rs` now sits above the two new `const`s instead of above `with_encounters`. I saw those lines in the diff and did not flag them; no `RS-*` rule covers it, so it correctly stays out of the ranked list, but it should have been in "Considered and not reported" as a note for a human. Run 1 also noted the `format!` + `AssertSqlSafe` SQL, which I did not mention (no rule covers it either).

**Side effect of the new wording:** the ranked list grew from 3 numbers to 8 and most new entries are `fair`. Items 2, 6, 7 and 8 are plausible reading-of-the-rule findings on an unpublished workspace; a person should expect to reject several of them. That is the intended trade (nothing real trimmed, cost paid in review effort).
