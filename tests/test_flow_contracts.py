"""Contract tests for the specify -> decompose -> implement/implementer flow.

These skills are prompts, so the tests pin the invariants that break silently when one file is
edited without the others: the graph of skill references, edge types, tracker operations, the
handoff protocol and the ADR 0004 review rules. An eval covers what a skill says, so most
wording is not pinned; the few safety rules no eval covers (never-clauses, blocking checks, merge and
tracking gates) are pinned by short regex anchors in `Invariants`, which survive rewording.
"""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
S = ROOT / "skills"


def read(*p):
    return (ROOT.joinpath(*p)).read_text()


def section(text, heading):
    """Body of the '## heading' section, up to the next '## '."""
    m = re.search(rf"^## {re.escape(heading)}[^\n]*\n(.*?)(?=^## |\Z)", text, re.S | re.M)
    assert m, f"no section {heading!r}"
    return m.group(1)


specify, decompose = read("skills/specify/SKILL.md"), read("skills/decompose/SKILL.md")
implement, implementer = read("skills/implement/SKILL.md"), read("skills/implementer/SKILL.md")
spec_mode = read("skills/implement/spec-mode.md")
impl_wt = read("skills/implement/work-tracking-dispatch.md")
both = implement + spec_mode + impl_wt
story_format = read("skills/specify/story-format.md")
trackers = {p.stem: p.read_text() for p in (S / "setup-project/trackers").glob("*.md")
            if "." not in p.stem and p.stem not in ("README",)}
FLOW = {"specify": specify, "decompose": decompose, "implement": implement, "implementer": implementer}


class Handoffs(unittest.TestCase):
    def test_slash_and_skill_references_resolve(self):
        names = {p.name for p in S.iterdir() if (p / "SKILL.md").exists()}
        for owner, text in FLOW.items():
            for ref in set(re.findall(r"anvil:([a-z-]+)", text)):
                with self.subTest(owner=owner, ref=ref):
                    self.assertIn(ref, names)

    def test_shared_story_format_is_reachable(self):
        self.assertTrue((S / "decompose" / "../specify/story-format.md").resolve().exists())
        for text, link in ((decompose, "../specify/story-format.md"), (specify, "story-format.md")):
            self.assertIn(link, text)

    def test_story_id_format_consistent(self):
        for name in ("specify", "decompose"):
            self.assertRegex(FLOW[name], r"US-NN")

    def test_next_step_chain(self):
        grill = read("skills/grill/SKILL.md")
        for command, text in (("/anvil:specify", section(grill, "Closing")),
                              ("/anvil:decompose", specify),
                              ("/anvil:implement <spec ref>", section(decompose, "Publish")),
                              ("implementer", implement)):
            self.assertIn(command, text)

    def test_invocability_matches_adr_0004(self):
        for name in ("specify", "decompose", "implement"):
            self.assertIn("disable-model-invocation: true", FLOW[name].split("\n---\n")[0], name)
        self.assertNotIn("disable-model-invocation", implementer.split("\n---\n")[0])

    def test_skills_invoked_by_skills_are_model_invocable(self):
        # boot invokes doctor with the Skill tool, so doctor must stay model-invocable.
        self.assertNotIn("disable-model-invocation", read("skills/doctor/SKILL.md").split("\n---\n")[0])


class Specify(unittest.TestCase):
    def test_template_sections_in_order(self):
        tpl = re.search(r"```md\n(## Problem Statement.*?)```", specify, re.S).group(1)
        heads = re.findall(r"^## (\w[\w -]*?)\s*(?:\(NEW\)|$)", tpl, re.M)
        self.assertEqual([h.strip() for h in heads], [
            "Problem Statement", "Solution", "User Stories", "Implementation Decisions",
            "Testing Decisions", "Threat Model", "Non-functional Requirements",
            "Acceptance Criteria", "Out of Scope", "Further Notes"])

    def test_template_criteria_carry_story_and_ac_ids(self):
        tpl = re.search(r"```md\n(## Problem Statement.*?)```", specify, re.S).group(1)
        self.assertRegex(section(tpl, "Acceptance Criteria"), r"- \[ \] US-NN AC-NN ")
        self.assertRegex(section(specify, "Self-check before publishing"), r"AC-NN.*(repeat|missing)")

    def test_grader_checks_ac_ids(self):
        import sys
        sys.path.insert(0, str(ROOT / "evals"))
        import fixture, graders
        spec = fixture.SPEC
        self.assertFalse([x for x in graders.grade_spec(spec) if "AC-" in x])
        dup = spec.replace("US-01 AC-02", "US-01 AC-01")
        self.assertTrue([x for x in graders.grade_spec(dup) if "AC-" in x])
        ghost = spec.replace("US-01 AC-02", "US-09 AC-01")
        self.assertTrue([x for x in graders.grade_spec(ghost) if "unknown story" in x])
        none = spec.replace("US-01 AC-02 ", "")
        self.assertTrue([x for x in graders.grade_spec(none) if "AC-" in x])

    def test_new_sections_are_marked(self):
        for h in ("Threat Model", "Non-functional Requirements", "Acceptance Criteria"):
            self.assertRegex(specify, rf"## {h}\s+\(NEW\)")

    def test_glossary_check_is_advisory(self):
        self.assertRegex(specify, r"Advisory.*never block")

    def test_adr_conflict_check_reads_layout_and_glossary_map(self):
        check = section(specify, "ADR conflict check")
        for path in ("`layout.md`", "`GLOSSARY-MAP.md`"):
            self.assertIn(path, check)
        self.assertRegex(section(specify, "Self-check before publishing"), r"ADR conflict check, below.*blocks")

    def test_criteria_check_uses_a_fresh_context_or_the_capability_map(self):
        check = section(specify, "Acceptance criteria check")
        for needle in ("fresh-context sub-agent", "capability map"):
            self.assertIn(needle, check)
        self.assertEqual(specify.count("harnesses.md"), 1)  # the one link every skill carries
        harnesses = read("skills/harnesses.md")
        self.assertIn("| Fresh-context sub-agent", harnesses)
        self.assertTrue(section(harnesses, "A fresh-context check without a sub-agent").strip())

    def test_checks_sit_before_publish(self):
        order = [specify.index(h) for h in ("## Self-check before publishing", "## ADR conflict check",
                                            "## Acceptance criteria check", "## Publish")]
        self.assertEqual(order, sorted(order))

    def test_requires_setup_files(self):
        for f in ("layout.md", "domain.md", "issue-tracker.md"):
            self.assertIn(f"docs/agents/{f}", specify)

    def test_body_limit_line_matches_every_adapter(self):
        line = re.compile(r"^Body limit: (\d+ characters|none)$", re.M)
        for name in ("github", "gitlab", "local", "orbit"):
            with self.subTest(adapter=name):
                self.assertRegex(trackers[name], line)
        # adapters that cannot know the limit must not invent one
        for name in ("jira", "linear"):
            self.assertNotRegex(trackers[name], r"^Body limit:", name)
        # the exact wording specify parses must be the wording in its own text
        for form in ("`Body limit: <N> characters`", "`Body limit: none`"):
            self.assertIn(form, specify)


class StoryFormat(unittest.TestCase):
    def test_convention(self):
        self.assertRegex(story_format, r"\*\*Undefined\*\*")
        self.assertRegex(story_format, r"\*\*Alias or misuse\*\*")

    def test_specify_story_template_uses_the_convention(self):
        tpl = re.search(r"### US-01.*?```", specify, re.S).group(0)
        for lead in ("**As a**", "**I want**", "**so that**"):
            self.assertIn(lead, tpl)


class Decompose(unittest.TestCase):
    def test_edge_types_and_default(self):
        self.assertEqual(set(re.findall(r"^   - `(merge|snapshot|release)`", decompose, re.M)),
                         {"merge", "snapshot", "release"})
        self.assertIn("**Default to `merge`**", decompose)

    def test_soft_links_are_named(self):
        for k in ("after", "ships_with", "related"):
            self.assertIn(f"`{k}`", decompose)

    def test_ticket_kinds(self):
        self.assertRegex(decompose, r"`agent`.*`human`")

    def test_self_check_covers_graph_invariants(self):
        chk = section(decompose, "Self-check before publishing")
        for needle in ("No cycles", "Every `blocked_by` id exists", "`parent:`", "`delivers:`"):
            self.assertIn(needle, chk)

    def test_delivers_carries_criterion_ids_and_pr_reads_them(self):
        chk = section(decompose, "Self-check before publishing")
        self.assertIn("`US-NN/AC-NN`", decompose)
        self.assertRegex(chk, r"(?i)acceptance criterion.*delivers")
        self.assertIn("`US-NN/AC-NN`", read("skills/pr/SKILL.md"))
        self.assertIn("`US-NN/AC-NN`", trackers["local"])

    def test_front_matter_fields_match_local_adapter(self):
        fields = re.search(r"\(`type: ticket`.*?`updated_at`\)", decompose, re.S).group(0)
        local = trackers["local"]
        for f in re.findall(r"`(?:\w+: )?(\w+)(?::[^`]*)?`", fields):
            if f in ("ticket", "todo"):
                continue
            with self.subTest(field=f):
                self.assertIn(f, local)

    def test_quiz_is_three_separate_questions(self):
        self.assertEqual(len(re.findall(r"^   \d\. ", section(decompose, "Process"), re.M)), 3)

    def test_wide_refactor_sequence(self):
        for w in ("expand", "migrate", "contract"):
            self.assertIn(w, decompose)

    def test_tracker_specific_rules_stay_in_the_adapters(self):
        for needle in ("publish batch", "`properties`", "trailer"):
            with self.subTest(needle=needle):
                self.assertNotIn(needle, decompose)
        orbit = trackers["orbit"]
        batch = re.search(r"^### publish batch\n(.*?)(?=^### |^## |\Z)", orbit, re.S | re.M).group(1)
        self.assertRegex(batch, r"(?i)final approval step")
        self.assertRegex(batch, r"(?i)instead of one command per")
        self.assertRegex(orbit, r"(?s)### touches.*?set it per issue")
        for name in ("github", "gitlab", "jira", "linear"):
            with self.subTest(adapter=name):
                self.assertRegex(trackers[name], r"(?s)### ticket fields\n.*last line")


class AdapterOperations(unittest.TestCase):
    REQUIRED = ["create spec", "create child", "link blocker", "link after", "link ships-with",
                "link related", "set kind", "move status", "assign to user", "fetch",
                "comment", "ticket reference", "ticket fields"]

    def test_ticket_fields_trailer_defined_once(self):
        readme = read("skills/setup-project/trackers/README.md")
        self.assertIn("`Anvil: repo <repo>; parent <US-NN>; delivers <US-NN>, <US-NN/AC-NN>`", readme)
        for name, text in trackers.items():
            with self.subTest(adapter=name):
                self.assertNotIn("Anvil: repo", text)

    def test_every_adapter_defines_required_operations(self):
        for name, text in trackers.items():
            heads = {h.strip().lower() for h in re.findall(r"^#{2,3} (.+)$", text, re.M)}
            for op in self.REQUIRED:
                with self.subTest(adapter=name, op=op):
                    self.assertIn(op, heads)

    def test_orbit_spec_overview_names_spec_headings(self):
        create_spec = section(trackers["orbit"], "Operations").split("### create child")[0]
        names = re.search(r'"sections":\[(.*?)\]', create_spec).group(1)
        for name in re.findall(r'"([^"]+)"', names):
            with self.subTest(heading=name):
                self.assertRegex(specify, rf"(?m)^## {re.escape(name)}$")

    def test_operations_named_by_skills_exist(self):
        orbit_wt = read("skills/setup-project/trackers/orbit.work-tracking.md")
        heads = {h.lower() for h in re.findall(r"^### (.+)$", orbit_wt, re.M)}
        for op in ("claim", "claim in worktree", "heartbeat", "checkpoint", "ask", "answer",
                   "finish", "takeover", "claim without overlap", "submit", "record gate", "review verdict"):
            with self.subTest(op=op):
                self.assertIn(op, heads)
                self.assertIn(f'"{op}"', both + implementer)

    def test_optional_ops_are_gated(self):
        orbit_wt = read("skills/setup-project/trackers/orbit.work-tracking.md")
        body = section(orbit_wt, "Optional operations")
        for op in ("claim without overlap", "submit", "record gate", "review verdict"):
            self.assertIn(f"### {op}", body)
        self.assertIn("Requires capability:", orbit_wt)

    def record_gate(self):
        orbit_wt = read("skills/setup-project/trackers/orbit.work-tracking.md")
        return re.search(r"^### record gate\n(.*?)(?=^### |\Z)", section(orbit_wt, "Optional operations"), re.S | re.M).group(1)

    def test_record_gate_names_the_property_and_its_gating(self):
        body = self.record_gate()
        self.assertRegex(body, r"^Requires capability: properties\n")
        self.assertRegex(body, r"orbit property set <key> anvil-gate")
        self.assertRegex(body, r"no `AC-NN` criterion|knows no `AC-NN`")
        self.assertRegex(body, r"`fingerprint`")

    def test_only_the_dispatcher_records_the_gate(self):
        self.assertRegex(self.record_gate(), r"Only the dispatcher runs it[^\n]*never the implementer")
        self.assertRegex(implementer, r"never write the gate property")
        self.assertNotRegex(implementer, r"run that with the gate")
        dispatch = read("skills/implement/work-tracking-dispatch.md")
        self.assertRegex(dispatch, r'"record gate", run it yourself after each gate run you accept')
        self.assertRegex(read("skills/implement/spec-mode.md"), r'run "record gate" on that gate\'s result file[^\n]*record approval')

    def test_submit_and_the_property_come_from_the_same_gate_run(self):
        self.assertRegex(self.record_gate(), r"exit code `orbit submit` recorded and the `anvil-gate` property must come from the same gate run[^\n]*submit\" again")
        self.assertRegex(read("skills/setup-project/trackers/orbit.work-tracking.md"), r"`<n>` is the gate's `exit_code`")

    def test_an_oversize_result_is_a_stop_that_names_the_size(self):
        body = self.record_gate()
        self.assertRegex(body, r"no indent")
        self.assertRegex(body, r"8192 bytes[^\n]*`INVALID_PROPERTY`[^\n]*stop and name its size, never a trimmed copy and never a silent skip")

    def test_policy_rules_are_five_and_the_gate_one_needs_properties(self):
        rules = read("skills/setup-project/trackers/orbit.policy-rules.md")
        self.assertEqual(len(re.findall(r"^\[\[policy\.rules\]\]$", rules, re.M)), 5)
        self.assertRegex(rules, r'name = "anvil-approve-gate"\ntransition = "approve"\nrequire_properties = \["anvil-gate"\]')
        self.assertRegex(rules, r"Five `\[\[policy\.rules\]\]`")
        self.assertRegex(rules, r"`anvil-approve-gate` also needs `properties`")

    def test_setup_project_lists_record_gate_and_five_rules(self):
        setup = read("skills/setup-project/SKILL.md")
        wt = setup[setup.index("### `docs/agents/work-tracking.md`"):setup.index("### Board members")]
        self.assertRegex(wt, r"Optional operations \(claim without overlap, submit, record gate, review verdict\)")
        f2 = re.search(r"^\*\*F2\.[^\n]*", setup, re.M).group(0)
        self.assertRegex(f2, r"all five `anvil-\*` rules")
        self.assertRegex(f2, r"lists `properties`[^\n]*`properties` but no review `workflow`")


class ImplementerProtocol(unittest.TestCase):
    def test_never_clauses(self):
        self.assertIn("never push", implementer)

    def test_blocked_protocol_shared_with_dispatcher(self):
        for text in (implementer, implement):
            self.assertIn("blocked: <id>", text)
        # every reason the implementer must stop for names the blocked report
        for reason in ("kind: human", "verify", "isolation", "wrong base"):
            self.assertRegex(implementer, rf"(?s){reason}.*blocked: <id>|blocked: <id>.*{reason}")

    def test_branch_and_worktree_naming_agree(self):
        for text in (both, implementer):
            self.assertIn("ticket/<id>", text)
        for text in (implementer, spec_mode):
            self.assertIn(".worktrees/<id>", text)
        self.assertIn("integration/<spec>", spec_mode)

    def test_isolation_values_agree(self):
        for v in ("worktree", "branch", "current"):
            self.assertIn(f"`{v}`", implementer)
        for v in ("worktree", "branch"):
            self.assertIn(f"`{v}`", both)

    def test_config_root_is_read_from_outside_the_worktree(self):
        # docs/agents may be gitignored or outside the repo, so a worktree may lack it
        for text in (implement, implementer):
            self.assertIn("config root", text)
        self.assertIn("<config root>/docs/agents/work-tracking.md", implementer)

    def test_tdd_is_mandatory(self):
        self.assertRegex(implementer, r'Skill tool with "tdd" before writing any code')

    def test_staging_is_explicit(self):
        self.assertIn("never `git add -A`, `git add .` or `git commit -a`", implementer)

    def test_isolation_confirmed_before_writing(self):
        for command in ("rev-parse --show-toplevel --abbrev-ref HEAD", "merge-base --is-ancestor"):
            self.assertIn(command, implementer)

    def test_report_contract(self):
        rep = section(implementer, "Report")
        for field in ("branch and the base", "commits", "verify command", "acceptance criterion",
                      "test seams", "untracked", "submit", "not met", "re-dispatch"):
            self.assertIn(field, rep)

    def test_report_has_one_evidence_row_per_criterion(self):
        rep = section(implementer, "Report")
        self.assertRegex(rep, r"one row per acceptance criterion[^\n]*`US-NN/AC-NN`")
        self.assertRegex(rep, r"columns[^\n]*criterion[^\n]*check[^\n]*result[^\n]*(raw|path)")
        self.assertRegex(rep, r"no recorded check[^\n]*`unmet`")
        self.assertRegex(rep, r"`ls`[^\n]*before you report")
        self.assertRegex(rep, r"gate knows no `AC-NN`[^\n]*whole-run[^\n]*log[^\n]*(same|every row)")
        self.assertRegex(rep, r"check and result are your own statement")
        self.assertRegex(rep, r"no `log`[^\n]*`none`[^\n]*`unmet`[^\n]*did not run")
        self.assertRegex(rep, r"`pass`[^\n]*after the fix[^\n]*never failed")
        step10 = section_of_step(spec_mode, "10")
        self.assertRegex(step10, r"table of the `implementer` skill's \"Report\"")
        self.assertRegex(step10, r"criterion ids[^\n]*acceptance criteria[^\n]*(read|fetch)[^\n]*tracker")
        self.assertRegex(implement, r"criterion[^\n]*table of the `implementer` skill's \"Report\"")

    def test_redispatch_modes_handled_on_both_sides(self):
        rd = section(implementer, "Re-dispatch")
        for mode in ("Review findings", "answer", "merge conflict"):
            self.assertIn(mode, rd)
        for needle in ("same `<name>`", "same brief"):
            self.assertIn(needle, both)

    def test_work_tracking_claim_forms(self):
        wt = section(implementer, "Work tracking")
        for form in ('"claim in worktree"', '"claim"'):
            self.assertIn(form, wt)
        self.assertIn("docs/agents/work-tracking.md", implement)


class ImplementDispatcher(unittest.TestCase):
    def test_spec_mode_lives_in_a_reference_file_read_only_for_a_spec(self):
        self.assertTrue((S / "implement" / "spec-mode.md").is_file())
        self.assertIn("[spec-mode.md](spec-mode.md)", section(implement, "6. Spec mode"))
        # none of the moved steps stay behind in SKILL.md
        for moved in ("Integration branches.", "Frontier.", "A merger subagent", "Clean up.",
                      "**Spec mode.**", "**Review loop (spec mode).**"):
            self.assertNotIn(moved, implement)

    def test_review_rules_adr_0004(self):
        adr = read("docs/adr/0004-implementers-run-a-model-invocable-steering-skill.md")
        self.assertIn("never the spec itself", spec_mode)
        self.assertIn("never the spec itself", adr)
        self.assertIn("2-round cap", adr)  # history: ADR 0009 replaced it, spec mode no longer holds it
        self.assertIn("The author never reviews its own work (ADR 0004)", spec_mode)

    def test_whole_spec_review_only_at_the_end(self):
        s7 = re.search(r"8\. \*\*Review\.\*\*.*", spec_mode).group(0)
        self.assertIn("and only this one, gets the whole spec", s7)
        self.assertIn("Open no PRs here", s7)

    def test_edge_semantics_match_decompose(self):
        for t in ("merge", "snapshot", "release"):
            for text in (decompose, spec_mode):
                self.assertIn(f"`{t}`", text)

    def test_branches_kept_on_cleanup(self):
        self.assertNotRegex(both, r"branch -D")
        self.assertRegex(spec_mode, r"Keep the `ticket/<id>` branches")

    def test_no_pushing_without_go_ahead(self):
        self.assertIn("do not push unless asked", implement)
        self.assertIn("Open no PRs here", spec_mode)


class KeyRules(unittest.TestCase):
    def test_implement_loop_and_summary(self):
        self.assertIn("Stop when nothing is runnable", spec_mode)
        self.assertRegex(section_of_step(spec_mode, "10"), r"tickets waiting on the user, tickets not done and why, and any unmet acceptance criteria")
        self.assertIn("recommending that the user open the PRs by running `/anvil:pr <spec ref>`", spec_mode)
        self.assertNotIn("draft PR", both)


class RuleSetHandoff(unittest.TestCase):
    """ADR 0005: one effective rule set path reaches code-review and every implementer."""

    def test_implement_builds_and_passes_the_rule_set(self):
        self.assertIn("skills/config/scripts/resolve.py", implement)
        for name, text in (("4. Build", implement), ("5. Review", implement), ("6. Spec mode", spec_mode)):
            with self.subTest(section=name):
                self.assertIn("`rules` path", section(text, name))

    def test_re_dispatch_policy(self):
        for name, text in (("5. Review", implement), ("6. Spec mode", spec_mode)):
            with self.subTest(section=name):
                body = section(text, name)
                self.assertIn("Only `hard` findings from presets and findings against the ticket", body)
                self.assertIn("`judgement` findings", body)
                self.assertIn("status report", body)
        self.assertIn("in the summary", section(spec_mode, "6. Spec mode"))

    def test_implementer_follows_the_rules(self):
        self.assertIn("`rules`: the path of the effective rule set", implementer)


def section_of_step(text, n):
    """The numbered step `n.` of a numbered list, up to the next numbered step."""
    return re.search(rf"^{n}\. .*?(?=^\d+\. |^### |\Z)", text, re.S | re.M).group(0)


class Invariants(unittest.TestCase):
    """Safety rules no eval covers. Each anchor is a short regex that survives rewording."""

    def holds(self, text, *patterns):
        for pattern in patterns:
            with self.subTest(pattern=pattern):
                self.assertRegex(text, pattern)

    def test_human_tickets_never_dispatched(self):
        self.holds(implement, r"`kind: human` is refused.*Never give it to an agent")
        self.holds(spec_mode, r"`kind: human` tickets are never dispatched")

    def test_user_only_skills_are_never_invoked(self):
        for text in (section(read("skills/grill/SKILL.md"), "Closing"), section(specify, "Publish"),
                     section(decompose, "Publish"), section_of_step(spec_mode, "10")):
            self.holds(text, r"user-only: do not ask whether to run it, invoke it, or dispatch it")
        self.holds(spec_mode, r"never this skill, which is user-only")

    def test_judgement_findings_never_re_dispatch(self):
        self.holds(section(implement, "5. Review"), r"only findings are `judgement` ones ends the loop",
                   r"`judgement` findings never re-dispatch")
        step7 = section_of_step(spec_mode, "8")
        self.holds(step7, r"only `hard` findings from presets and findings against the spec",
                   r"Fix the findings that policy selects")
        self.assertNotRegex(step7, r"Fix all findings")

    def test_soft_edges_never_block(self):
        self.holds(spec_mode, r"`after`, `related` and `ships_with` never block")
        self.holds(decompose, r"`after` \(.*not a blocker\)")

    def test_never_clauses(self):
        self.holds(implementer, r"never ask the user, never review your own work, never merge into the "
                                r"integration branch, never push")
        self.holds(spec_mode, r"you never do hands-on work", r"never merge and never push")

    def test_merge_and_frontier_rules(self):
        self.holds(spec_mode, r"upstream ticket is merged into its repo's integration branch",
                   r"abort the merge and re-dispatch", r"not merged: report it and keep its dependents blocked",
                   r"same path in `touches`.*dispatch only the first")

    def test_work_tracking_gates(self):
        self.holds(section(implement, "7. Work tracking"), r"Only when `docs/agents/work-tracking.md` exists",
                   r"otherwise do not read it and nothing here applies")
        self.holds(spec_mode, r"`--steal`\) is only for a claim held by another identity",
                   r"Surface every open ask of an escalation event at each status report",
                   r"\[work-tracking-dispatch.md\]\(work-tracking-dispatch.md\)")
        self.assertNotRegex(spec_mode, r"(?<![/-])`work-tracking\.md`")

    def test_rule_set_handoff(self):
        build = section(implement, "4. Build")
        self.holds(build, r"`--language` from each", r"`--standards`", r"`--guideline` from each",
                   r"skipped with a note and are not an error", r"never staged or committed")
        self.holds(section(implement, "5. Review"), r"same `rules` path")
        self.holds(section(spec_mode, "6. Spec mode"), r"one rules file per context", r"same `rules` path")

    def test_specify_blocking_checks(self):
        for name in ("ADR conflict check", "Size check"):
            self.holds(section(specify, name), r"Publish nothing")
        self.holds(section(specify, "Acceptance criteria check"), r"only the draft spec body")

    def test_implementer_handoffs(self):
        self.holds(implementer, r"never write it into `layout.md`", r"`current`: only from the brief, never from `layout.md`",
                   r"never from a worktree", r"reported, not forced")
        self.holds(implement, r"Never write `verify` into `layout.md`")


class GateWiring(unittest.TestCase):
    """ADR 0009: ticket mode and the implementer call the gate script, never run verify by hand."""
    by_hand = re.compile(r"(?i)(?<!gate )\b(?:run|runs|running)\b[^.\n]{0,20}\bthe verify command\b")

    def test_both_skills_call_the_gate_script(self):
        gate = "../implement/scripts/gate.py"
        self.assertTrue((S / "implementer" / gate).resolve().is_file())
        self.assertRegex(implementer, r"python3 -B <gate> --repo <worktree> --ticket <id> --base <base> --verify <verify>")
        self.assertIn(gate, implementer)
        self.assertRegex(section(implement, "4. Build"), r'Skill tool with "implementer"')  # implement reaches the gate through it
        self.assertRegex(section(implement, "5. Review"), r"runs the gate")

    def test_no_instruction_to_run_verify_by_hand(self):
        for name, text in (("implement", implement), ("implementer", implementer)):
            with self.subTest(skill=name):
                self.assertIsNone(self.by_hand.search(text))

    def test_implementer_never_edits_what_the_gate_trusts(self):
        self.holds_in(section(implementer, "Gate"), r"Never edit the gate script, the `verify:` entry of `layout.md` "
                      r"or the file its `test_config:` names")

    def test_a_gate_that_could_not_run_is_a_blocker_not_a_pass(self):
        self.holds_in(section(implementer, "Gate"), r"could not run: a stop under \"Blocked\", never a pass")

    def test_gate_state_stays_outside_the_worktree(self):
        self.holds_in(section(implementer, "Gate"), r"--out <repo>/\.scratch/gate", r"under `worktree` isolation .* outside the worktree",
                      r"under `branch` or `current` they land untracked in the checkout, so stage only named paths")

    def test_stop_is_the_one_word_for_a_halt(self):
        self.assertNotRegex(implementer, r"(?i)\bblockers?\b")

    def test_exactly_three_escalation_events(self):
        blocked = section(implementer, "Blocked")
        self.assertEqual(len(re.findall(r"^\d\. ", blocked, re.M)), 3)
        self.holds_in(blocked, r"Three stops are escalation events", r"not an escalation event: it waits for the final report")
        self.assertNotRegex(implement, r"(?i)waits for the final report")
        self.holds_in(implement, r"for an escalation event \(its \"Blocked\" section")

    def test_a_bad_spec_is_asked_about_never_amended(self):
        self.holds_in(section(implementer, "Blocked"), r"contradictory.*both\) verbatim|Quote the conflicting passages verbatim",
                      r"Never amend the spec, the ticket or its criteria")

    def test_gate_names_match_the_script(self):
        gate = read("skills/implement/scripts/gate.py")
        for flag in ("--repo", "--ticket", "--base", "--verify", "--removes-tests"):
            self.assertIn(flag, gate)
        for event in ("attempt_cap", "no_progress", "tamper", "unattributed"):
            self.assertIn(f'"{event}"', gate)

    def holds_in(self, text, *patterns):
        for pat in patterns:
            self.assertRegex(text, re.compile(pat, re.S | re.I), pat)


class SpecModeGate(GateWiring):
    """ADR 0009: spec mode calls the gate script, uses its cap, gates each integration branch and escalates for three events only."""
    step = lambda self, n, name: section_of_step(spec_mode, str(n))
    gate_para = re.search(r"\*\*Gate\.\*\*[^\n]*", spec_mode).group(0)

    def test_spec_mode_calls_the_gate_script_and_no_2_round_cap(self):
        self.holds_in(self.gate_para, r"never a verify run by hand", r"`implementer` skill's \"Gate\" section", r"`--ticket-files`")
        self.assertNotRegex(spec_mode, r"(?i)\b2[- ]rounds?\b")
        self.assertIsNone(self.by_hand.search(spec_mode))
        self.assertNotRegex(spec_mode, r"(?i)\bruns? verify\b")

    def test_integration_gate_names_both_outcomes(self):
        s7 = self.step(7, "Integration gate")
        self.holds_in(s7, r"after every ticket", r"--ticket-files <name>=<paths>", r"`attributed`: the branch goes back to the one ticket[^\n]*Re-dispatch",
                      r"`blocked` with an `escalation`[^.]*escalation event", r"`not_run`[^.]*third escalation event, never a pass")
        self.assertIn("8. **Review.**", spec_mode)

    def test_the_boards_cap_and_the_gates_cap_are_one_number(self):
        self.holds_in(spec_mode, r"Board's `max_attempts` rule[^.]*same number as the gate's cap")

    def test_spec_mode_asks_only_for_escalation_events(self):
        self.holds_in(self.step(4, "Dispatch"), r"for an escalation event[^.;]*[^;]*;\s*any other stop waits for the final summary")
        self.holds_in(self.step(6, "Repeat"), r"every question an escalation event left")
        self.assertNotRegex(spec_mode, r"every question a `blocked")
        self.assertNotRegex(spec_mode, r"(?i)report the ticket as blocked")

    def test_a_merge_that_fails_its_gate_is_reset(self):
        merge = re.search(r"\*\*Merge\.\*\*[^\n]*", spec_mode).group(0)
        self.holds_in(merge, r"When it does not pass, the merger resets `integration/<spec>` to its tip from before the merge[^.]*not merged")

    def test_each_gate_has_its_own_ticket_name(self):
        self.holds_in(self.gate_para, r"`<id>` for a gate run after a merge[^.]*`integration-<spec>` for the gate of step 7")
        self.holds_in(self.step(7, "Integration gate"), r"--ticket integration-<spec>")
        self.assertNotIn("--ticket integration/<spec>", spec_mode)

    def test_a_failing_post_fix_gate_is_an_escalation_event(self):
        self.holds_in(self.step(8, "Review"), r"When that gate does not pass, it is an escalation event")

    def test_a_failing_integration_branch_is_marked_failing_in_the_report(self):
        self.holds_in(self.step(10, "Summary"), r"gate's `verdict`[^.]*failing")


    def resume(self):
        return re.search(r"\*\*Resume\.\*\*[^\n]*", self.step(1, "Read the graph")).group(0)

    def test_a_dispatch_resumes_from_the_recorded_state(self):
        self.holds_in(self.resume(), r"the Board under work tracking[^.]*`anvil-gate` property[^.]*local file", r"\.scratch/gate/<id>\.json`",
                      r"A passed ticket gets no implementer", r"re-dispatched \(step 4\)[^.]*first such ticket: it reuses `ticket/<id>`")

    def test_resume_reads_a_pass_from_both_records_and_none_else(self):
        self.holds_in(self.resume(), r"compact JSON[^.]*\"record gate\"", r"ticket's own run state under `<repo>/\.scratch/gate`",
                      r"only when both[^.]*`verdict` `passed` with `exit_code` 0[^.]*otherwise[^.]*not a pass")

    def test_resume_treats_the_stale_dispatch_marker_as_a_hint(self):
        self.holds_in(self.resume(), r"stale `\.scratch/dispatch\.json`[^.]*read it to learn which ticket was running[^.]*not passed unless its record says passed[^.]*remove or rewrite it[^.]*Dispatch marker")

    def test_resume_keeps_blocked_tickets_as_stops(self):
        self.holds_in(self.resume(), r"`blocked`[^.]*stays a stop[^.]*do not re-dispatch it until the user answers \(steps 4 and 6\)\. Only a ticket with no record or a `failed` one is re-dispatched \(step 4\)")

    def test_resume_attempt_rule_is_for_tickets_without_a_pass(self):
        self.holds_in(self.resume(), r"Never delete or rewrite the gate files of a ticket without a pass[^\n]*attempt count")
        self.assertNotRegex(self.resume(), r"each ticket's attempt count lives there and never resets")

    def test_resume_states_the_unchecked_pass_as_a_shortcut(self):
        self.holds_in(self.resume(), r"shortcut: a passed record is not compared with the branch[^.]*upgrade")


class PrStewardLines(unittest.TestCase):
    report = section(read("skills/pr/SKILL.md"), "8. Report")

    def test_report_lists_one_steward_line_per_opened_pr_with_its_folder(self):
        self.assertRegex(self.report, r"(?i)one `/steward` line per .*opened.* repo path")

    def test_a_reused_pr_gets_no_steward_line(self):
        self.assertRegex(self.report, r"(?i)already existed gets no line")

    def test_steward_lines_depend_on_the_tools_not_on_harness_detection(self):
        self.assertRegex(self.report, r"(?i)only when .*`/steward`")
        self.assertRegex(self.report, r"(?i)no harness detection|never detect")
        self.assertIn("ADR 0007", self.report)


class SetupProjectRename(unittest.TestCase):
    def test_no_live_file_names_the_old_skill(self):
        self.assertTrue((S / "setup-project/SKILL.md").exists())
        self.assertFalse((S / "setup").exists())
        old = re.compile(r"anvil:setup(?!-project)|skills/setup/")
        for p in ROOT.rglob("*"):
            rel = p.relative_to(ROOT).as_posix()
            if (not p.is_file() or rel.startswith((".git/", ".worktrees/", "issues/", "docs/verification/"))
                    or re.match(r"docs/adr/000[1-5]", rel) or rel == "tests/test_flow_contracts.py" or p.suffix in (".pyc", ".png")):
                continue
            with self.subTest(file=rel):
                self.assertIsNone(old.search(p.read_text(errors="ignore")))

    def test_no_bare_setup_names_the_skill(self):
        bare = re.compile(r"`setup`|\b[Ss]etup's (?:Standards|Board|refresh|review|question|new isolation)")
        for p in [ROOT / "README.md", *(ROOT / "skills").rglob("*.md")]:
            with self.subTest(file=p.relative_to(ROOT).as_posix()):
                self.assertIsNone(bare.search(p.read_text()))


class ImplementWorkTrackingReference(unittest.TestCase):
    def test_rules_live_in_a_reference_file_read_only_when_the_project_tracks_work(self):
        self.assertTrue((S / "implement" / "work-tracking-dispatch.md").is_file())
        self.assertIn("[work-tracking-dispatch.md](work-tracking-dispatch.md)", section(implement, "7. Work tracking"))
        # the dispatcher-side rules no longer sit in SKILL.md
        for moved in ("Implementer side.", "renews its own lease", "keep that `<name>` for every re-dispatch"):
            self.assertNotIn(moved, implement)
            self.assertIn(moved, impl_wt)

    def test_skill_md_stays_within_the_character_limit(self):
        self.assertLessEqual(len(implement), 8000)


class WorkflowArgsDefinedOnce(unittest.TestCase):
    def test_harnesses_points_at_the_workflow_header_and_does_not_copy_its_args(self):
        text = read("skills", "harnesses.md")
        self.assertNotRegex(text, r"tickets: \[\{[^\n]*\}\]")
        self.assertRegex(text, r"implement-loop\.js[^.\n]*`args`[^.\n]*header")


if __name__ == "__main__":
    unittest.main()
