# Comments: issues-e1c8e4

<!-- orbit:comment {"author":"claude","created_at":"2026-12-10T19:34:44.372188Z"} -->
Tested with two resumed headless turns (claude -p, then --resume) in a scratch single-repo project with local tracker, a spec and 3 stories. Not a live terminal session.
Turn 1 stopped at the quiz: numbered list of 4 tickets (kind, parent, blocked_by with edge types, what each delivers) plus 5 questions covering granularity and split/merge. Nothing published.
Turn 2 asked to merge two tickets and split another: published tickets changed accordingly (02+03 merged into 'tag and filter', 04 split into search-index and search-endpoint), edges and parents correct, README table generated.
Findings: (1) turn 1 claimed there were no story files although .scratch/notes/stories/ had three; likely the run lacked Glob, but decompose should list the stories dir explicitly. (2) The quiz did not separately ask 'does each ticket depend only on tickets that gate it' (skill step 6 lists it). (3) parent/delivers use story file names (US-01-tag-a-note) rather than the front-matter id (US-01), which is what issue-tracker.md defines but reads oddly.
<!-- /orbit:comment -->

<!-- orbit:comment {"author":"claude","created_at":"2026-12-10T19:34:44.499407Z"} -->
Both criteria met in the scratch run; see findings comment.
<!-- /orbit:comment -->
