# Comments: issues-46c0vz

<!-- orbit:comment {"author":"claude","created_at":"2026-12-11T12:51:06.526037Z"} -->
Grill decisions (Q1-Q7):
- Q1: actors in bold, glossary terms in italic, every occurrence in a story; no links, no brackets.
- Q2: the marking rule and glossary check live once in a reference file inside skills/specify/, which decompose points at. First verify a skill can read another skill's folder.
- Q3: each adapter doc records its body limit (verify GitHub ~65k and Jira ~32k first). specify warns near it, stops over it, never truncates.
- Q4: no migration and no dual support for the old pointer layout; the README says it is unsupported.
- Q5 (amended): local tracker, GitHub and GitLab are in scope as child issues. Jira and Linear are covered by extending ISSUES-11 and ISSUES-12. Orbit rendering is ORBIT-224.
- Q6: story = heading "### US-01 <title>" plus a "Repo: <name>" line in multi-repo only; no status. Add Story, Spec and Actor to GLOSSARY.md.
- Q7: ship finds tickets by parent and delivers story ids; PR body formatting stays out of scope.
<!-- /orbit:comment -->

<!-- orbit:comment {"author":"claude","created_at":"2026-12-11T13:00:06.060104Z"} -->
Merged via PR 17.
<!-- /orbit:comment -->
