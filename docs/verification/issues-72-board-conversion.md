# Profiled Boards moved to the standard workflow (ISSUES-72)

Run on 2026-12-11 through the `orbit` CLI (0.18.0) from each repo, by a script that follows the ticket's mapping. Each Board is its own git repo and carries a local `pre-bedrock-conversion` tag taken before the first change; roll back with `git -C <board> checkout pre-bedrock-conversion -- config.toml` plus `git -C <board> reset --hard pre-bedrock-conversion`. Nothing was pushed.

Method: remove the profile record, add a temporary workflow holding the old and the standard statuses with one temporary transition per target, transition every issue by the mapping (labels added where mapped), then drop `[workflow]` so the standard template applies.

| Board | Before | After | Doctor before | Doctor after | Released with a comment |
|---|---|---|---|---|---|
| lumiquo | Ready 8, Done 30, In Progress 4 | ready 12, done 30 | healthy | healthy | LUMIQUO-25, -28, -5, -7 |
| eztally | Ready 11, Done 50, In Progress 10 | ready 21, done 50 | healthy | healthy | EZTALLY-6, -8, -9, -40, -55, -37, -58, -17, -46, -48 |
| koinkids | done 326, ready 12, triage 2, cancelled 2 | done 326, ready 14 (2 with `needs-triage`), cancelled 2 | healthy | healthy | none |
| exatiq | done 61, ready 13, cancelled 2 | unchanged | 76 CORRUPT_TASK errors | healthy | none |
| teramigo-hub | Done 640, Cancelled 25, Ready 45, In Progress 1 | done 640, cancelled 25, ready 46 | healthy | healthy | TERAMIGO-685 |
| atlas | Done 71, Triage 10, In Progress 1 | done 72, ready 10 (9 with `needs-triage`) | healthy | healthy | none |

- **exatiq** needed no transitions: its issue files already used the standard lowercase statuses, and only the profile's `[workflow]` made Orbit reject them. Removing it made the Board readable.
- **atlas** finished in a second pass: ATLAS-75 held a live claim during the first run, so it was skipped and the temporary workflow kept. Once its holder finished it (status Done), the rerun dropped the custom workflow. Nobody's claim was taken over.
- **Leases:** all ten eztally and all four lumiquo released issues had expired leases (latest 2026-11-20), read from each Board's backup tag. TERAMIGO-685 had no assignee and no lease.
- **Not checked:** `needs-info` mapping, because no Board had a `Needs Info` issue.
