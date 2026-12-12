# Walkthrough model

Use this contract only while authoring or checking a change walkthrough. It is evidence and explanation, never tracker state. Helpers use Python's standard library and invoke Git/gh with argument arrays. Collector failures exit nonzero; do not turn them into empty successful evidence.

## Shape

```json
{
  "title": "Explain the order change",
  "scope": ["opaque ticket or spec reference"],
  "repositories": [
    {
      "id": "github.com/example/orders",
      "base": "0000000000000000000000000000000000000000",
      "head": "1111111111111111111111111111111111111111",
      "comparison": "base-to-head",
      "dirty": false,
      "diff": "complete collected diff kept internally",
      "omissions": []
    }
  ],
  "evidence": [
    {
      "id": "handler",
      "kind": "source",
      "repository": "github.com/example/orders",
      "revision": "1111111111111111111111111111111111111111",
      "path": "src/handler.ts",
      "start": 1,
      "end": 1,
      "excerpt": "exact committed source line"
    }
  ],
  "goal": {
    "text": "Make order processing explicit",
    "status": "Inferred",
    "evidence": ["handler"],
    "reason": "The changed handler makes this effect observable; intent is not documented"
  },
  "flows": [
    {
      "id": "request",
      "title": "Request processing",
      "steps": [
        {
          "id": "handle",
          "text": "The handler processes the request",
          "status": "Observed",
          "evidence": ["handler"]
        }
      ],
      "connections": []
    }
  ],
  "gaps": [],
  "omissions": []
}
```

The hashes and source above are placeholders for shape, not a usable evidence fixture. Copy real collector output into `repositories`; record all unresolved scope in `gaps`. Preserve collector omissions, PR state, comparison kind and merge SHA. Repo identities are case-sensitive strings and must be unique within the model. Qualify identities by comparison reference if multiple comparisons belong to one repo.

## Evidence and claims

- `source`: requires repository, recorded revision, relative path, inclusive positive start/end lines and exact excerpt. The revision is the recorded base/head or, when present, PR merge commit. Source excerpts are checked against committed content, not a dirty checkout.
- `diff`: requires repository, recorded revision and an exact nonempty excerpt from that comparison's collected `diff`. Add a `reference` naming the file/hunk. This check proves membership, not that the excerpt supports the claim.
- `context`: requires repository, recorded revision, an exact excerpt and a `reference` identifying the ticket/spec/PR field. The revision associates intent with a comparison; it does not claim tracker text is version-controlled. Check context excerpts against the fetched text manually. Context supports stated intent, not observed runtime connections on its own.

Evidence ids are unique across the model. Every goal, step and connection has `text`, `status` and an `evidence` list. Each may also have a concise nonempty `title` used as its diagram label; `text` remains the complete claim. Observed and Inferred require known evidence ids; Inferred additionally requires a `reason`. Unknown may have no evidence but requires a `reason` and appears in the rendered gaps. Rationale that cannot be supported belongs in a separate Inferred/Unknown step or in gaps; do not hide it inside an Observed behavioral claim.

Each flow has a unique `id`, `title`, nonempty `steps` and `connections`. Step ids are unique within their flow. A connection has `from` and `to` step ids in that same flow, plus claim fields. Its text names the actual relationship (call, event, shared data, configuration dependency); only assert sequence when read in source. A flow can contain steps from several repos through their evidence references. Independent flows have no implied ordering. Missing repos have no invented comparison record: list them in gaps and use Unknown claims where useful.

`gaps` and `omissions` are lists of nonempty strings. A gap is missing knowledge or scope; an omission is evidence deliberately excluded, unavailable, redacted, or shortened. Either makes the output visibly partial. Include unread scope, unsupported rationale, binary/LFS content, failed retrieval, skipped generated files, output truncation and incompatible revisions where applicable. Collectors do not truncate text, but cannot detect truncation introduced by the surrounding tool interface or prove that external content was retrieved.

## Commands

Resolve `<helper>` from the installed skill, not the consumer repo's working directory.

```text
python3 -B <helper> validate <model.json>
python3 -B <helper> validate <model.json> --repo github.com/example/orders=/absolute/orders
python3 -B <helper> render <model.json>
python3 -B <helper> render <model.json> --export <chosen-directory>
python3 -B <helper> render <model.json> --export <chosen-directory> --html
```

Repeat `--repo IDENTITY=PATH` for each local comparison. Structural validation checks references and schema; local source verification additionally compares line excerpts with `git show` for mapped repositories. The JSON report lists `checked_sources` (checks attempted; failures remain in `errors`) and `unchecked_sources` (no local mapping). An `ok` result means the requested checks passed, not that unchecked evidence is verified. Check remote excerpts manually or identify the missing coverage as a gap before presenting. It does not certify the explanation, remote source, intent, deployed configuration or cross-repo compatibility. A revision's existence is checked during collection and local source verification, not by the structural validator alone.

`render` prints Markdown without creating a file. Export refuses any existing destination filename, including symlinks, and preflights both files before writing either. No overwrite flag is provided. Rendered Markdown escapes authored text; HTML displays that text inertly, encoding symbols once, and needs no external assets. HTML renders an offline repository-lane diagram with labeled steps and connections, a detail inspector, filtering, individually movable step cards and repository lanes, card resizing from edges or a hover/focus-revealed corner control, lane resizing from the left, right or bottom edge or its corner control, automatic lane resizing around member cards, a reset control, pan/zoom/fit controls, keyboard and button alternatives to dragging and resizing, collapse/expand lanes, flow navigation and a reading view. Repository comparisons appear in a responsive disclosure above the workbench, open for up to three repositories and collapsed for larger sets; PR links and filters show owner/repository and PR number. Narrow screens start in reading view. Flow, step, view and filters are retained in URL fragments for direct links and browser Back navigation; changing flows clears filters. Layout controls are collapsed beneath evidence references, and expanded canvas mode keeps keyboard focus inside the workbench. Neither format embeds raw diffs, source excerpts, PR bodies, local checkout paths or the model. Evidence references retain identities, revision SHAs and source anchors. Review prose and citations for sensitive material before exporting. Export models or evidence separately only with explicit permission.

The Git collector uses a direct base-to-head tree comparison. A GitHub PR comparison follows GitHub's PR diff semantics; it is labeled `pull-request`, not presented as a direct tree comparison. PR collection records metadata before and after the diff and rejects revision, state, draft-flag, title or body movement; transient changes that move away and back between reads cannot be detected by this check. Fetch immutable Git commits locally when a stronger reproducibility check is required. Authentication failures are reported to the user, not worked around.
