"""Contract tests for the specify -> decompose -> implement/implementer flow.

These skills are prompts, so the tests pin the invariants that break silently when one file is
edited without the others: shared formats, handoff protocol, tracker operations, ADR 0004.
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
        self.assertIn("../specify/story-format.md", decompose)
        self.assertIn("story-format.md", specify)

    def test_story_id_format_consistent(self):
        for name in ("specify", "decompose"):
            self.assertRegex(FLOW[name], r"US-NN")
        self.assertIn("### US-01", specify)
        self.assertIn("`### US-NN`", decompose)

    def test_next_step_chain(self):
        grill = read("skills/grill/SKILL.md")
        self.assertIn("/anvil:specify", section(grill, "Closing"))
        self.assertIn("/anvil:decompose", specify)
        self.assertIn("/anvil:implement <spec ref>", section(decompose, "Publish"))
        for closing in (section(grill, "Closing"), section(specify, "Publish"), section(decompose, "Publish")):
            self.assertIn("Show the command in a code block", closing)
            self.assertIn("user-only: do not ask whether to run it, invoke it, or dispatch it", closing)
        self.assertIn("implementer", implement)

    def test_invocability_matches_adr_0004(self):
        for name in ("specify", "decompose", "implement"):
            self.assertIn("disable-model-invocation: true", FLOW[name].split("\n---\n")[0], name)
        self.assertNotIn("disable-model-invocation", implementer.split("\n---\n")[0])
        self.assertIn("never this skill, which is user-only", spec_mode)

    def test_skills_invoked_by_skills_are_model_invocable_and_documented(self):
        # boot invokes doctor with the Skill tool, so doctor must stay model-invocable and be named.
        self.assertNotIn("disable-model-invocation", read("skills/doctor/SKILL.md").split("\n---\n")[0])
        self.assertIn("`doctor` (called by `boot`)", read("CODING_STANDARDS.md"))
        self.assertIn("`doctor`, called by `boot`", read("CONTRIBUTING.md"))
        self.assertIn("`--root`", read("skills/boot/SKILL.md"))


class Specify(unittest.TestCase):
    def test_template_sections_in_order(self):
        tpl = re.search(r"```md\n(## Problem Statement.*?)```", specify, re.S).group(1)
        heads = re.findall(r"^## (\w[\w -]*?)\s*(?:\(NEW\)|$)", tpl, re.M)
        self.assertEqual([h.strip() for h in heads], [
            "Problem Statement", "Solution", "User Stories", "Implementation Decisions",
            "Testing Decisions", "Threat Model", "Non-functional Requirements",
            "Acceptance Criteria", "Out of Scope", "Further Notes"])

    def test_new_sections_marked_and_self_checked(self):
        for h in ("Threat Model", "Non-functional Requirements", "Acceptance Criteria"):
            self.assertRegex(specify, rf"## {h}\s+\(NEW\)")
        self.assertIn("Write \"None, because <reason>\"", specify)

    def test_size_check_is_blocking_and_glossary_advisory(self):
        size = section(specify, "Size check")
        self.assertIn("Publish nothing", size)
        self.assertIn("never truncate", size)
        self.assertIn("10%", size)
        self.assertRegex(specify, r"Advisory.*never block")

    def test_adr_conflict_check_blocks_unstated_conflicts(self):
        check = section(specify, "ADR conflict check")
        self.assertIn("Implementation Decisions name", check)
        self.assertIn("`layout.md`", check)
        self.assertIn("`GLOSSARY-MAP.md`", check)
        self.assertIn("not only the root `docs/adr/`", check)
        self.assertIn("Contradicts <repo>/ADR-NNNN, because", check)
        self.assertIn("Publish nothing", check)
        self.assertIn("name the ADR with its repo", check)
        self.assertIn("never writes or supersedes an ADR", check)
        self.assertIn("/anvil:grill", check)
        self.assertIn("`domain-modeling`", check)
        self.assertRegex(check, r"no ADRs.*passes")
        self.assertRegex(section(specify, "Self-check before publishing"), r"ADR conflict check, below.*blocks")
        # where the paths come from, what <repo> means, and the user's way to keep a conflict
        self.assertIn("`layout.md` alone is enough for a single-repo project", check)
        self.assertIn("`<repo>` is the repo name", check)
        self.assertIn("keep the decision and state the contradiction with a reason", check)
        self.assertIn("the user's call", check)

    def test_acceptance_criteria_checked_in_a_fresh_context(self):
        check = section(specify, "Acceptance criteria check")
        self.assertIn("fresh-context sub-agent", check)
        self.assertIn("not a fork of this conversation", check)
        self.assertIn("only the draft spec body", check)
        self.assertIn("never a tracker reference", check)
        self.assertIn("could not verify without the conversation", check)
        self.assertIn("rewrite", check)
        self.assertIn("not checked again", check)
        self.assertIn("known limit", check)
        self.assertIn("measure the size check after the rewrites", check)
        # the self-check list points to the section and no longer holds the writer's own judgement
        chk = section(specify, "Self-check before publishing")
        self.assertNotIn("could be checked by someone who hasn't read the conversation", chk)
        self.assertIn("flags criteria it could not verify", chk)

    def test_criteria_check_without_a_sub_agent_follows_the_capability_map(self):
        check = section(specify, "Acceptance criteria check")
        self.assertIn("capability map", check)
        self.assertEqual(specify.count("harnesses.md"), 1)  # the one link every skill carries
        harnesses = read("skills/harnesses.md")
        self.assertIn("| Fresh-context sub-agent", harnesses)
        fallback = section(harnesses, "A fresh-context check without a sub-agent")
        self.assertIn("separate pass", fallback)
        self.assertIn("only the text it names", fallback)
        self.assertIn("same context", fallback)

    def test_checks_sit_before_publish(self):
        order = [specify.index(h) for h in ("## Self-check before publishing", "## ADR conflict check",
                                            "## Acceptance criteria check", "## Publish")]
        self.assertEqual(order, sorted(order))
        self.assertIn("before \"create spec\"", specify)
        self.assertIn("The ADR conflict check and the acceptance criteria check run before \"create spec\"", specify)
        self.assertNotIn("Both new checks", specify)

    def test_criteria_rewrite_uses_only_what_the_conversation_states(self):
        check = section(specify, "Acceptance criteria check")
        self.assertIn("only facts the conversation states", check)
        self.assertIn("say which and stop", check)

    def test_requires_setup_files(self):
        for f in ("layout.md", "domain.md", "issue-tracker.md"):
            self.assertIn(f"docs/agents/{f}", specify)
        self.assertIn("/anvil:setup-project", specify)

    def test_stories_have_no_status_and_no_child_issues(self):
        self.assertIn("No status", specify)
        self.assertIn("tickets are the only child issues", specify)

    def test_body_limit_line_matches_every_adapter(self):
        line = re.compile(r"^Body limit: (\d+ characters|none)$", re.M)
        for name in ("github", "gitlab", "local", "orbit"):
            with self.subTest(adapter=name):
                self.assertRegex(trackers[name], line)
        # adapters that cannot know the limit must not invent one
        for name in ("jira", "linear"):
            self.assertNotRegex(trackers[name], r"^Body limit:", name)
        # the exact wording specify parses must be the wording in its own text
        self.assertIn("`Body limit: <N> characters`", specify)
        self.assertIn("`Body limit: none`", specify)


class StoryFormat(unittest.TestCase):
    def test_convention(self):
        self.assertIn("**bold**", story_format)
        self.assertIn("*italic*", story_format)
        self.assertIn("never blocks", story_format)
        self.assertRegex(story_format, r"\*\*Undefined\*\*")
        self.assertRegex(story_format, r"\*\*Alias or misuse\*\*")

    def test_specify_story_template_uses_the_convention(self):
        tpl = re.search(r"### US-01.*?```", specify, re.S).group(0)
        self.assertIn("**As a**", tpl)
        self.assertIn("**I want**", tpl)
        self.assertIn("**so that**", tpl)


class Decompose(unittest.TestCase):
    def test_edge_types_and_default(self):
        self.assertEqual(set(re.findall(r"^   - `(merge|snapshot|release)`", decompose, re.M)),
                         {"merge", "snapshot", "release"})
        self.assertIn("**Default to `merge`**", decompose)
        self.assertIn("every edge type is `snapshot`, `merge` or `release`", decompose)

    def test_ticket_body_holds_no_fields(self):
        # section() would stop at the template's own "## What to build" heading.
        content = decompose[decompose.index("## Ticket content"):decompose.index("## Self-check")]
        self.assertIn("nothing before the first heading", content)
        self.assertIn("`ticket fields`", content)

    def test_soft_links_never_block(self):
        for k in ("after", "ships_with", "related"):
            self.assertIn(f"`{k}`", decompose)
        self.assertIn("not a blocker", decompose)

    def test_ticket_kinds(self):
        self.assertRegex(decompose, r"`agent`.*`human`")
        self.assertIn("every human ticket has a checklist", decompose)

    def test_self_check_covers_graph_invariants(self):
        chk = section(decompose, "Self-check before publishing")
        for needle in ("No cycles", "Every `blocked_by` id exists", "`parent:`", "`delivers:`",
                       "Glossary check", "read"):
            self.assertIn(needle, chk)

    def test_one_repo_per_ticket(self):
        self.assertIn("exactly one repo", decompose)
        self.assertIn("`Repo:` line", decompose)

    def test_front_matter_fields_match_local_adapter(self):
        fields = re.search(r"\(`type: ticket`.*?`updated_at`\)", decompose, re.S).group(0)
        local = trackers["local"]
        for f in re.findall(r"`(?:\w+: )?(\w+)(?::[^`]*)?`", fields):
            if f in ("ticket", "todo"):
                continue
            with self.subTest(field=f):
                self.assertIn(f, local)

    def test_quiz_is_three_separate_questions(self):
        self.assertIn("three separate questions", decompose)
        self.assertEqual(len(re.findall(r"^   \d\. ", section(decompose, "Process"), re.M)), 3)

    def test_wide_refactor_sequence(self):
        for w in ("expand", "migrate", "contract"):
            self.assertIn(w, decompose)


class AdapterOperations(unittest.TestCase):
    REQUIRED = ["create spec", "create child", "link blocker", "link after", "link ships-with",
                "link related", "set kind", "move status", "assign to user", "fetch",
                "comment", "ticket reference", "ticket fields"]

    def test_ticket_fields_trailer_defined_once(self):
        readme = read("skills/setup-project/trackers/README.md")
        self.assertIn("`Anvil: repo <repo>; parent <US-NN>; delivers <US-NN>, <US-NN>`", readme)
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
                   "finish", "takeover", "claim without overlap", "submit", "review verdict"):
            with self.subTest(op=op):
                self.assertIn(op, heads)
                self.assertIn(f'"{op}"', both + implementer)

    def test_optional_ops_are_gated(self):
        for op in ("claim without overlap", "submit", "review verdict"):
            body = section(read("skills/setup-project/trackers/orbit.work-tracking.md"), "Optional operations")
            self.assertIn(f"### {op}", body)
        self.assertIn("Requires capability:", read("skills/setup-project/trackers/orbit.work-tracking.md"))


class ImplementerProtocol(unittest.TestCase):
    def test_never_clauses(self):
        self.assertIn("You never ask the user, never review your own work, never merge into the integration branch, never push", implementer)
        self.assertIn("never push", implementer)

    def test_blocked_protocol_shared_with_dispatcher(self):
        self.assertIn("blocked: <id>", implementer)
        self.assertIn("blocked: <id>", implement)
        # every reason the implementer must stop for names the blocked report
        for reason in ("kind: human", "verify", "isolation", "wrong base"):
            self.assertRegex(implementer, rf"(?s){reason}.*blocked: <id>|blocked: <id>.*{reason}")

    def test_branch_and_worktree_naming_agree(self):
        for text in (both, implementer):
            self.assertIn("ticket/<id>", text)
        self.assertIn(".worktrees/<id>", implementer)
        self.assertIn(".worktrees/<id>", spec_mode)
        self.assertIn("integration/<spec>", spec_mode)

    def test_isolation_values_agree(self):
        for v in ("worktree", "branch", "current"):
            self.assertIn(f"`{v}`", implementer)
        for v in ("worktree", "branch"):
            self.assertIn(f"`{v}`", both)
        # 'current' is only ever user-requested, never persisted
        self.assertIn("only from the brief, never from `layout.md`", implementer)
        self.assertIn("only when the user asks for it in words", implement)

    def test_config_root_is_read_from_outside_the_worktree(self):
        # docs/agents may be gitignored or outside the repo, so a worktree may lack it
        for text in (implement, implementer):
            self.assertIn("config root", text)
        self.assertIn("never from a worktree", implementer)
        self.assertIn("<config root>/docs/agents/work-tracking.md", implementer)

    def test_tdd_is_mandatory(self):
        self.assertRegex(implementer, r'Skill tool with "tdd" before writing any code')
        self.assertIn("It is not optional", implementer)
        self.assertIn("a blocker", implementer)

    def test_staging_is_explicit(self):
        self.assertIn("never `git add -A`, `git add .` or `git commit -a`", implementer)
        self.assertIn("no AI attribution", implementer)

    def test_isolation_confirmed_before_writing(self):
        self.assertIn("rev-parse --show-toplevel --abbrev-ref HEAD", implementer)
        self.assertIn("merge-base --is-ancestor", implementer)
        self.assertIn("never re-create or reset", implementer)

    def test_report_contract(self):
        rep = section(implementer, "Report")
        for field in ("branch and the base", "commits", "verify command", "acceptance criterion",
                      "test seams", "untracked", "submit", "not met", "re-dispatch"):
            self.assertIn(field, rep)
        self.assertIn('Never a placeholder, and never "see above"', rep)

    def test_redispatch_modes_handled_on_both_sides(self):
        rd = section(implementer, "Re-dispatch")
        for mode in ("Review findings", "answer", "merge conflict"):
            self.assertIn(mode, rd)
        for needle in ("same `<name>`", "same brief"):
            self.assertIn(needle, both)

    def test_work_tracking_claim_forms(self):
        wt = section(implementer, "Work tracking")
        self.assertIn('"claim in worktree" under `isolation: worktree`', wt)
        self.assertIn('"claim" under `branch`', wt)
        self.assertIn("docs/agents/work-tracking.md", implement)


class ImplementDispatcher(unittest.TestCase):
    def test_spec_mode_lives_in_a_reference_file_read_only_for_a_spec(self):
        self.assertTrue((S / "implement" / "spec-mode.md").is_file())
        pointer = section(implement, "6. Spec mode")
        self.assertIn("[spec-mode.md](spec-mode.md)", pointer)
        self.assertIn("only when the input is a spec", pointer.lower())
        self.assertIn("ticket mode", pointer.lower())
        # none of the moved steps stay behind in SKILL.md
        for moved in ("Integration branches.", "Frontier.", "A merger subagent", "Clean up.",
                      "**Spec mode.**", "**Review loop (spec mode).**"):
            self.assertNotIn(moved, implement)
        self.assertIn("Work tracking (spec mode)", spec_mode)
        self.assertIn("Work tracking (spec mode)", impl_wt)

    def test_human_tickets_never_dispatched(self):
        self.assertIn("Never give it to an agent", implement)
        self.assertIn("never dispatched", spec_mode)

    def test_review_rules_adr_0004(self):
        adr = read("docs/adr/0004-implementers-run-a-model-invocable-steering-skill.md")
        self.assertIn("never the spec itself", spec_mode)
        self.assertIn("never the spec itself", adr)
        self.assertIn("2 rounds", spec_mode)
        self.assertIn("2-round cap", adr)
        self.assertIn("The author never reviews its own work (ADR 0004)", spec_mode)
        self.assertIn("never merge", spec_mode.lower())

    def test_whole_spec_review_only_at_the_end(self):
        s7 = re.search(r"7\. \*\*Review\.\*\*.*", spec_mode).group(0)
        self.assertIn("and only this one, gets the whole spec", s7)
        self.assertIn("Open no PRs here", s7)

    def test_edge_semantics_match_decompose(self):
        for t in ("merge", "snapshot", "release"):
            self.assertIn(f"`{t}`", decompose)
            self.assertIn(f"`{t}`", spec_mode)
        self.assertIn("`after`, `related` and `ships_with` never block", spec_mode)

    def test_orchestrator_does_no_hands_on_work(self):
        self.assertIn("you never do hands-on work", spec_mode)
        self.assertIn("code-review", spec_mode)

    def test_branches_kept_on_cleanup(self):
        self.assertIn("Keep the `ticket/<id>` branches", spec_mode)
        self.assertNotRegex(both, r"branch -D")

    def test_no_pushing_without_go_ahead(self):
        self.assertIn("do not push unless asked", implement)
        self.assertIn("Open no PRs here", spec_mode)

    def test_layout_is_never_given_verify_by_implement(self):
        self.assertIn("Never write `verify` into `layout.md` here", implement)
        self.assertIn("never write it into `layout.md`", implementer)


class KeyRules(unittest.TestCase):
    """Rules that define what each skill is for; found unprotected by line-deletion mutation."""

    def test_specify_synthesizes_and_stops_when_thin(self):
        self.assertIn("Do NOT interview the user", specify)
        self.assertIn("say which and stop", specify)
        self.assertIn("Check with the user that they match", specify)
        self.assertIn("Run the self-check, fix what fails", specify)

    def test_specify_story_rules(self):
        self.assertIn("numbered from `01`, stable once published", specify)
        self.assertIn("split into one per repo", specify)
        self.assertIn("One behaviour per story", specify)
        self.assertIn("contains only story headings and their bodies", specify)

    def test_specify_self_check_items(self):
        chk = section(specify, "Self-check before publishing")
        for needle in ("unique `US-NN` heading", "every occurrence inside a story",
                       "flags criteria it could not verify",
                       "names its repo", "this one blocks"):
            self.assertIn(needle, chk)

    def test_specify_does_not_touch_parent_or_glossary(self):
        self.assertIn("Do not close or modify any pre-existing parent issue", specify)
        self.assertIn("never edit a glossary", specify)

    def test_story_format_rules(self):
        self.assertIn("No links and no brackets", story_format)
        self.assertIn("Titles stay plain", story_format)
        self.assertIn("keeps the story's marking", story_format)
        self.assertIn("Check only marked terms", story_format)
        self.assertIn("GLOSSARY-MAP.md", story_format)

    def test_decompose_slicing_rules(self):
        self.assertIn("vertical, not a layer", decompose)
        self.assertIn("fits one fresh context window", decompose)
        self.assertIn("Prefactoring comes first", decompose)
        self.assertRegex(decompose, r"`parent` story.*except pure prefactoring")
        self.assertIn("lists them in `delivers`", decompose)

    def test_decompose_edge_conditions(self):
        self.assertIn('"Different repo" alone is not a reason', decompose)
        self.assertIn('"Web calls the API" is not a reason', decompose)
        self.assertIn("downstream waits for the upstream merge", decompose)

    def test_decompose_publish_rules(self):
        self.assertIn("blockers first", decompose)
        self.assertIn("write nothing until the user approves", decompose)
        self.assertIn("leaves the Board unchanged", decompose)
        self.assertIn("Do not close or modify the spec", decompose)
        self.assertIn("Keep paths and code snippets out of the body", decompose)
        self.assertIn("rewrite only the generated table, never the whole file", decompose)

    def test_decompose_stops_without_setup_or_story_format(self):
        self.assertIn("If one is missing, tell the user to run `/anvil:setup-project` and stop", decompose)
        self.assertIn("If it cannot be read, say so and stop", decompose)
        self.assertIn("Do not claim there are no stories until you have read that section", decompose)

    def test_implement_ticket_mode_rules(self):
        self.assertIn("State the ticket's title before doing anything else", implement)
        self.assertIn("ticket mode does not build a spec", implement)
        self.assertIn("Do not restate them here, and never paste them as text for a subagent", implement)
        for opt in ("worktree + don't ask again (recommended)", "worktree, just this time",
                    "new branch + don't ask again", "new branch, just this time"):
            self.assertIn(opt, implement)
        self.assertIn("Show that diff first and warn that the file is shared", implement)
        self.assertIn("Do not merge, and do not push unless asked", implement)

    def test_implement_spec_mode_orchestration(self):
        self.assertIn("Pass context pointers only", spec_mode)
        self.assertIn("git -C <repo> branch integration/<spec> <base>", spec_mode)
        self.assertIn("Stop on a dirty tree under `branch` isolation", spec_mode)
        self.assertIn("a ticket is on the frontier when it is `kind: agent`, not done", spec_mode.lower())
        self.assertIn("never repeat ticket text to a subagent", spec_mode.lower().replace("; never", "; never"))

    def test_implement_frontier_and_merge(self):
        self.assertIn("the upstream ticket is merged into its repo's integration branch", spec_mode)
        self.assertIn("the user has confirmed the artifact and the version to pin", spec_mode)
        self.assertIn("When two frontier tickets of one repo list the same path in `touches`".lower(), spec_mode.lower())
        self.assertIn("A merger subagent merges the reviewed `ticket/<id>` into `integration/<spec>`", spec_mode)
        self.assertIn("On a conflict it does not resolve anything: abort the merge and re-dispatch", spec_mode)
        self.assertIn("mark the ticket done through the adapter's \"move status\"", spec_mode)
        self.assertIn("not merged: report it and keep its dependents blocked", spec_mode)
        self.assertIn("A ticket that fails or leaves an acceptance criterion unmet", spec_mode)

    def test_implement_loop_and_summary(self):
        self.assertIn("Stop when nothing is runnable", spec_mode)
        self.assertIn("waiting on you", spec_mode)
        self.assertIn("recommending that the user open the PRs by running `/anvil:pr <spec ref>`", spec_mode)
        self.assertNotIn("draft PR", both)
        self.assertIn("`git branch -d` refuses them", spec_mode)
        self.assertIn("tickets waiting on the user, tickets not done and why, and any unmet acceptance criteria", spec_mode)

    def test_implement_work_tracking_gate(self):
        self.assertIn("when it is absent, ignore section 7 entirely", implement)
        self.assertIn("[work-tracking-dispatch.md](work-tracking-dispatch.md)", implement)
        self.assertIn("`--steal`", spec_mode)
        self.assertIn("Surface every open ask at each status report", spec_mode)
        self.assertIn("`max_attempts` replaces step 5's 2-round cap", spec_mode)

    def test_implementer_brief_and_flow(self):
        self.assertIn("the base ref (the integration branch in spec mode)", implementer)
        self.assertIn("under work tracking: your agent `<name>`", implementer)
        self.assertIn("Say which base you used", implementer)
        self.assertIn("Never chain creating the worktree and writing files in one command", implementer)
        self.assertIn("Write every file by its absolute path inside the worktree", implementer)
        self.assertIn("Never check out the base in the main checkout first", implementer)
        self.assertIn("refuse a dirty `git -C <repo> status --porcelain`", implementer)
        self.assertIn("run it and see it fail", implementer)
        self.assertIn("A skipped check is not a pass", implementer)
        self.assertIn("merge the integration branch tip into your branch before reporting", implementer)
        self.assertIn("Inspect `git status` and `git diff` first", implementer)

    def test_implementer_blocked_and_tracking(self):
        self.assertIn("worded so the user can answer it without reading your work", implementer)
        self.assertIn("do not work around it by other means", implementer)
        self.assertIn("A claim refused because someone else holds the ticket is reported, not forced", implementer)
        self.assertIn("A failing call switches work tracking off for the rest of the run", implementer)
        self.assertIn("progress ending `@<sha>`", implementer)
        self.assertIn("Submit again after each re-dispatch", implementer)
        self.assertIn("Read `git log <base>..` before changing anything", implementer)
        self.assertIn("never invent one", implementer)


class RuleSetHandoff(unittest.TestCase):
    """ADR 0005: one effective rule set path reaches code-review and every implementer."""

    def test_implement_builds_and_passes_the_rule_set(self):
        self.assertIn("skills/config/scripts/resolve.py", implement)
        self.assertIn(".scratch/standards/<context>.md", implement)
        self.assertIn("`rules` path", section(implement, "4. Build"))
        self.assertIn("same `rules` path", section(implement, "5. Review"))
        self.assertIn("same `rules` path", section(spec_mode, "6. Spec mode"))

    def test_resolver_call_contract(self):
        build = section(implement, "4. Build")
        for text in (
            "`../config/scripts/resolve.py`, relative to this installed SKILL.md",
            "Resolve its absolute path once as `<resolver>`",
            "`--language` from each `standards[].language`",
            "without it the resolver loads no language rules",
            "in neither the shipped catalog nor the machine Library",
            "name it in your report as a skipped language",
            "a `standards[].source` that is a path goes to `--standards`",
            "a path-valued `design` entry goes to `--standards` too",
            "`--guideline` from each `guidelines` entry by name",
            "entries not on this machine are skipped with a note and are not an error",
            "Only a real resolver error stops the run",
            "is never staged or committed",
        ):
            with self.subTest(text=text):
                self.assertIn(text, build)

    def test_spec_mode_builds_one_rules_file_per_context(self):
        spec = section(spec_mode, "6. Spec mode")
        self.assertIn("one rules file per context, so a repo with several contexts gets several", spec)
        self.assertIn("the `rules` path of the ticket's context", spec)
        self.assertNotIn("each repo's `rules` path", spec)
        self.assertNotIn("Fix all findings", spec)
        self.assertIn("Fix the findings that policy selects", spec)

    def test_judgement_only_review_ends_the_loop(self):
        self.assertIn("a review whose only findings are `judgement` ones ends the loop", section(implement, "5. Review"))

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
        self.assertIn("Follow the rule set at `rules` while you build", implementer)


class SetupProjectRename(unittest.TestCase):
    def test_no_live_file_names_the_old_skill(self):
        self.assertTrue((S / "setup-project/SKILL.md").exists())
        self.assertFalse((S / "setup").exists())
        self.assertIn("name: setup-project\n", read("skills/setup-project/SKILL.md"))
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
        pointer = section(implement, "7. Work tracking")
        self.assertIn("[work-tracking-dispatch.md](work-tracking-dispatch.md)", pointer)
        self.assertIn("`docs/agents/work-tracking.md` exists", pointer)
        self.assertIn("[work-tracking-dispatch.md](work-tracking-dispatch.md)", implement.split("## Read first")[0])
        # the dispatcher-side rules no longer sit in SKILL.md
        for moved in ("Implementer side.", "renews its own lease", "keep that `<name>` for every re-dispatch"):
            self.assertNotIn(moved, implement)
            self.assertIn(moved, impl_wt)

    def test_spec_mode_names_each_work_tracking_file_unambiguously(self):
        # the project's file is only ever written with its docs/agents/ path
        self.assertNotIn("`work-tracking.md`", spec_mode)
        self.assertNotIn("work-tracking.md's", spec_mode)
        # the skill's own file is reached only through a relative link
        self.assertIn("[work-tracking-dispatch.md](work-tracking-dispatch.md)", spec_mode)
        # the review loop and the open-ask rule live in spec-mode.md's own part
        shared = next(l for l in spec_mode.splitlines() if l.lstrip().startswith("- Shared files:"))
        self.assertIn('review loop in "Work tracking (spec mode)" below', shared)
        repeat = next(l for l in spec_mode.splitlines() if l.startswith("6. **Repeat.**"))
        self.assertIn('while an ask is open ("Work tracking (spec mode)" below)', repeat)

    def test_skill_md_stays_within_the_character_limit(self):
        self.assertLessEqual(len(implement), 8000)


if __name__ == "__main__":
    unittest.main()

