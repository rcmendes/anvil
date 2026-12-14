# Story format

Shared by `specify` (writing stories) and `decompose` (quoting them into tickets). Define the convention here and nowhere else.

## Highlight convention

- Actors in **bold**; glossary terms in *italic*. Mark every occurrence inside a story, not only the first.
- No links and no brackets: a reader resolves a term through the glossary, not through the text.
- Titles stay plain: trackers do not render Markdown in titles.
- A ticket body quoting a story keeps the story's marking.

## Glossary check (advisory)

Run it over the stories and, for `decompose`, over each ticket body. It never blocks, never edits a glossary, and lists its findings in the final report.

1. Find the glossaries. Single-repo: the one glossary (no `GLOSSARY-MAP.md`). Multi-repo: for a story with a `Repo:` line, that repo's glossary via `GLOSSARY-MAP.md`; otherwise all glossaries.
2. Check only marked terms and known aliases, to avoid false positives.
3. Report:
   - **Undefined**: a marked term with no glossary entry. Quote the term. In a ticket body, this includes a term the ticket introduces that no story names.
   - **Alias or misuse**: a known alias (an `_Avoid_` entry) used instead of the canonical term, or a term used against its definition. Quote the sentence.
4. Close with a suggestion to run `/anvil:grill` or `domain-modeling` for gaps.
