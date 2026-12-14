# Orbit review policy rules

Offered by `/bedrock:setup-project` question F2, only after work tracking was accepted on Orbit. Four `[[policy.rules]]` entries for the Board's `config.toml`, which make the Board itself refuse a broken review loop. Orbit applies them to every surface, so a self-review or an approval without evidence fails with `POLICY_VIOLATION`.

Requires: `orbit capabilities --json` returns `ok`, lists `policy` in `data.capabilities`, and lists `submit`, `approve` and `request_changes` under `data.workflow.transitions` (a `minimal` workflow has none of them).

```toml
[[policy.rules]]
name = "bedrock-no-self-approve"
transition = "approve"
distinct_from = ["author"]

[[policy.rules]]
name = "bedrock-no-self-changes"
transition = "request_changes"
distinct_from = ["author"]

[[policy.rules]]
name = "bedrock-approve-evidence"
transition = "approve"
require_properties = ["evidence"]

[[policy.rules]]
name = "bedrock-review-attempts"
transition = "request_changes"
max_attempts = <cap>
```

- `author` is whoever last ran `orbit submit` on the ticket; the reviewer (`--by`) must be another identity.
- `evidence` is the property `orbit submit` records, so an approval is refused only for a ticket that reached review without a submit.
- `<cap>` is the number of request-changes verdicts allowed per ticket (default 3). The next one escalates the ticket to `needs_human` instead of returning it to its implementer, as "review verdict" in `orbit.work-tracking.md` describes.
- Rule names are fixed: a rule whose name is already in the file is left as it is, so a re-run adds nothing twice.
