---
name: standards-review
description: "Review code against the project's standards files (language presets, custom files and, if the project chose them, design profiles), rank the findings, and file the ones the user approves as tickets. Reviews the current change by default; never edits code. Use when the user wants a standards or design review of their work, a folder, or the whole codebase."
disable-model-invocation: true
---

# Standards review

Review code against **standards files**, rank the **findings**, and let the user decide which become tickets. The skill never edits code.

`../config/library/format.md` is the only definition of a rule, the `standards` and `design` keys in `layout.md`, overriding by id, and the decisions file. Follow it; this skill does not restate it. The decisions behind this are in bedrock's ADR 0003.

## Read first

- `docs/agents/layout.md` (contexts, `standards`, `design`). If it is missing, point the user at `/bedrock:setup-project`, then continue with this skill's fallback: one context at the repo root, presets for every detected language, and no design profile; say in the report that the fallback was used because `layout.md` is missing.
- `docs/agents/issue-tracker.md` (tracker operations), needed only to file tickets. If it is missing, run the review anyway and say at step 5 that tickets cannot be filed until `/bedrock:setup-project` has run.
- The glossary of each repo or context the review touches (`GLOSSARY.md`, or the path `layout.md` gives), so findings and tickets use the project's terms. With no `layout.md`, read `GLOSSARY.md` at the repo root when it exists.
- `docs/agents/standards-decisions.md`, if it exists.
- `../config/library/format.md`. If it cannot be read, say so and stop.

## 1. Pick the scope

The argument decides. Ask only when it is ambiguous.

- **No argument: the change you are working on.** The branch against the default branch (`git diff <default>...HEAD`) plus uncommitted changes (staged, unstaged and untracked files). If both are empty, say so and stop.
- **A ref** (commit, branch, tag): `git diff <ref>...HEAD`, plus uncommitted changes. Check it resolves with `git rev-parse <ref>` first.
- **Paths**: those files, or every file under those folders, as they are now.
- **`all`**, optionally narrowed to a context name or a folder: every file under it. Before reading anything, count the files in scope and warn: how many files, that the review will be slow and costly, and that only the top 30 findings go in the report while the full list goes to a file. Ask whether to continue or narrow it, and wait. Never start `all` without that answer.

Make a list of the files in scope. Skip generated and vendored files (lock files, `node_modules`, `build`, `dist`, `vendor`, files marked generated), and say how many were skipped.

## 2. Load the standards

For each file in scope, find its context from `layout.md` (the context whose `path` holds it; the workspace level in a single repo). When `layout.md` is missing, use the fallback context named above. Read that context's `standards` and `design` keys, or the workspace ones when the context has none, exactly as `format.md` defines; with no `layout.md`, both keys are absent.

1. **Languages**: detect each file's language from its extension (the extensions `format.md` lists, or the `extensions` a custom entry gives). Files with no known language are reviewed only by `any` entries (design profiles).
2. **Resolve, per context and language**: the rules are never merged by hand. Run the resolver once per language found in the context, and once with no `--language` when files have no known language:

   `python3 ../config/scripts/resolve.py --language <language> [--design <name>]... [--standards <path>]... --out .scratch/standards/<context>-<language>.md`

   `--design` takes each name in the context's `design` key, `--standards` each custom file its `standards` key names for that language (relative to the folder holding `docs/agents/`). Use the workspace keys when the context has none. Never pass `--guideline`: guidelines have no ids or severities and produce no findings. The resolver merges preset, the Library under `$BEDROCK_HOME` (default `~/.bedrock`) and the project files by id, drops `off` rules, and keeps an entry only for the languages in its `applies-to`, so a design entry for one language is never checked on files of another and an `any` entry covers every group. Review each group's files against that group's output file only; the sub-agents get that path, not the Library or the plugin folders.
3. **No machine config is normal**: with no `~/.bedrock` the resolver uses the shipped presets alone, so the review runs in CI and in a cloud session. Its JSON answer lists `missing`, each entry or file the project names that is not on this machine; skip it, list it in the report as a note ("not on this machine, skipped") with the files affected, and still complete the review. The resolver exits with an error only for an `off` rule with no **Why**; report that rule id and stop.
4. **Skipped languages**: a language found in scope with no preset and no custom file is not reviewed. List it in the report with the files affected. Never guess rules for a language that has none.

## 3. Review

Facts from the code come from sub-agents that return summaries, not file contents. Review a group inline, with the same brief, when it has about 10 files or fewer or when you are yourself a sub-agent. Otherwise run one sub-agent per context-and-language group, in parallel and in the foreground (batch large groups by folder). Give each:

- the files to read, the rules that apply to them, from the group's resolved file (id, rule, why, severity, any `Check`), and, for design profiles, the language's `In <language>` lines;
- the brief: "Report every place a file breaks a rule. For each: rule id, file, line range, the quoted lines (at most 5), and one sentence on how it breaks the rule, and your confidence that it is noise, not a true breach: `low`, `fair` or `high`. Report a rule only where the code visibly breaks it; do not guess. In the `change` and ref scopes report only code on lines the change adds or modifies; in `paths` and `all`, whole files. For a `hard` design rule, run its `Check` and report only if the check fails. Report nothing for code the rule does not cover."

Then:

- **Drop remembered rejections.** Skip a finding whose rule id and file match an entry in `docs/agents/standards-decisions.md`. Count them and say how many were skipped; do not list them.
- **Trim noise.** Drop only a finding with `high` noise confidence: you are highly confident it is not a true breach, because the rule is about a different kind of code than the one flagged (a construction rule on a private plain-data struct, an argument rule on a field, a public-API rule on an internal target) or the code is not on a line the change touched. Keep every finding with `low` or `fair` noise confidence, however small its impact, and any `hard` finding whose `Check` failed; when unsure between `fair` and `high`, rate `fair`. Count the dropped findings and name each in one short clause (rule id, file, why) in a "Trimmed as noise" line of the report, so the user can overrule; keep them out of both lists.
- **Dedupe.** The same rule at the same lines is one finding. Two different rules on the same lines with the same fix stay as separate rows in the structured list and become one number in the ranked list that names both rule ids.

## 4. Produce the two lists

**Structured list**: every finding that survived step 3, one row each, with: rule id, file, line range, the quoted lines, severity, and the profile (the preset or custom file it came from, or the design profile). Findings in a design profile are marked with its name; language findings with the language.

**Ranked list**: the same findings in this order, each with a number, the reason it ranks where it does, and a **recommended fix** in one or two sentences (what to change, never a patch):

1. Severity: `hard` above `judgement`.
2. Spread: how many places in scope break the same rule; a rule broken in many places ranks above one broken once. Findings of one rule can be grouped under one number if the same fix applies to all; the places stay listed.
3. Cost to fix: cheaper fixes first.
4. Tie: file path, then rule id.

The ranking is advisory. The reason shown is the user's handle to reorder it.

Where the lists go:

- **Change, ref, paths**: both lists in the report.
- **`all`**: the report holds the ranked list's top 30 and the counts; the full structured and ranked lists are written to `.scratch/standards-review/<date>-<scope>.md` (the scratchpad when the repo has no `.scratch/`), and the report names the path.

Also in the report: scope and file count, whether `layout.md` was missing and the fallback was used, languages and profiles applied, languages skipped, how many findings the decisions file removed, and the "Trimmed as noise" line.

## 5. Approval

Ask for a decision on each finding in the ranked list, never in bulk without a say: the user approves or rejects every number, or says "approve all" or "reject the rest" explicitly. Wait. For `all`, decide over the top 30 and offer the next 30 on request.

- **Approved**: if `docs/agents/issue-tracker.md` is missing, say tickets cannot be filed until `/bedrock:setup-project` has run, and stop here. Otherwise file one ticket per finding (or per grouped number) through the operations in `docs/agents/issue-tracker.md`, by name: `create child` with the finding's title, a body of the rule id and its rule, the places with quoted lines, the recommended fix and an acceptance checklist ("the rule no longer breaks at these places"), then `set kind` to `agent`. There is no spec, so omit the parent unless the adapter requires one and the user names it. Never move code or change status. Report each ticket's reference.
- **Rejected**: ask once, as one batched question for all rejected findings, listing them by number. For each, the user picks:
  1. **Not now** (the default): do nothing; it can come up again.
  2. **Remember here**: add an entry to `docs/agents/standards-decisions.md`, in `format.md`'s entry format, with the date and the user's reason. Ask for the reason; do not write one for them.
  3. **Never for this rule**: add an `off` override with a **Why** to the project's custom standards file for that language or profile, as `format.md` describes. If there is none, ask where to create it and add its entry to the `standards` key (or `design`) in `layout.md`.

The skill writes the decisions file or a custom standards file only after that answer, only the entries it names, and shows each change after. It does not edit any other file, and never edits the reviewed code.

## Self-check before reporting

- The scope was the change unless the user said otherwise, and `all` was not started without the size warning answered.
- Every finding quotes real lines from a file in scope, names a rule id that exists in a loaded file, and none comes from an `off` rule, a guideline or a skipped language.
- No finding that matches an entry in the decisions file (same rule id and file) is listed.
- The ranked list is ordered by severity, then spread, then cost, and each entry has its reason and a recommended fix.
- Nothing was written to code, the decisions file or a custom standards file before its answer; tickets were filed only for approved findings.
- Skipped languages and entries the resolver reported as `missing` are listed, not dropped silently.

## Limits

- Ranking by spread counts places within the scope reviewed, so a narrow scope under-ranks a widespread rule. Narrow scopes are for speed; run `all` to see the real spread.
- Judgement rules are a model's reading of the code and can be wrong; that is why the user decides each finding.
