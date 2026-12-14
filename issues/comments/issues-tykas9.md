# Comments: issues-tykas9

<!-- orbit:comment {"author":"claude","created_at":"2026-12-13T15:14:29.638244Z"} -->
Decided in ADR 0004: implementer skill, review in orchestrator, no workaround on refusal
<!-- /orbit:comment -->

<!-- orbit:comment {"author":"rodrigomendes","created_at":"2026-12-13T15:16:01.914103Z"} -->
Reopened: ADR 0004 is being grilled before close.
<!-- /orbit:comment -->

<!-- orbit:comment {"author":"rodrigomendes","created_at":"2026-12-14T01:06:23.083315Z"} -->
Decided in ADR 0004 (grilled): implementers run the model-invocable bedrock:implementer skill; the orchestrator reviews each ticket before merge (ticket as spec) plus a final whole-spec review; same-name re-dispatch. Verified in two scratch spec-mode runs (local tracker, then Orbit with work tracking): subagents loaded implementer with no refusal, used tdd, and code-review ran to the end. Commits 41a4080, 38c98fa, c5d0786 (0.3.0), 7c3f471, 55fb3f2, bd768c7 on specify-next-step. Not yet run: re-dispatch on findings/answers/conflicts, and the final fixes in bd768c7.
<!-- /orbit:comment -->
