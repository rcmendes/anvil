"""The eval graders must accept a known-good output and reject known-bad ones, or the evals prove nothing."""
import json
import re
import shutil
import subprocess
import sys
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "evals"))
import fixture, graders, run  # noqa: E402


class SpecGrader(unittest.TestCase):
    def test_good_spec_passes(self):
        self.assertEqual(graders.grade_spec(fixture.SPEC), [])

    def bad(self, old, new, expect):
        text = fixture.SPEC.replace(old, new, 1)
        self.assertNotEqual(text, fixture.SPEC)
        self.assertTrue(any(expect in f for f in graders.grade_spec(text)), graders.grade_spec(text))

    def test_missing_section(self):
        self.bad("## Threat Model", "## Risks", "sections")

    def test_empty_new_section(self):
        self.bad("None, because a month of *Postings* is small.", "", "empty NEW section")

    def test_unmarked_glossary_term(self):
        self.bad("my *Statement* for a month", "my Statement for a month", "not italic")

    def test_alias_free_but_status_rejected(self):
        self.bad("### US-02 Reject an invalid month\n", "### US-02 Reject an invalid month\nStatus: todo\n", "has a status")

    def test_missing_repo_line(self):
        self.bad("Repo: web\n", "", "Repo line")

    def test_story_ids_must_be_sequential(self):
        self.bad("US-03", "US-05", "sequential")

    def test_unbolded_template(self):
        self.bad("**so that**", "so that", "As a / I want / so that")


def make_feature(tmp, tickets):
    feat = Path(tmp) / "f"
    (feat / "issues").mkdir(parents=True)
    for name, fm, body in tickets:
        (feat / "issues" / f"{name}.md").write_text(f"---\n{fm}\n---\n{body}")
    return feat


BODY = "## What to build\nx\n\n## Acceptance criteria\n- [ ] a\n"


def fm(id, repo, parent, blocked="[]", delivers="[]", kind="agent"):
    return (f"id: {id}\ntitle: t\ntype: ticket\nstatus: todo\nkind: {kind}\nrepo: {repo}\nspec: s\n"
            f"parent: {parent}\ndelivers: {delivers}\nblocked_by: {blocked}\n")


class TicketGrader(unittest.TestCase):
    def grade(self, tickets):
        with tempfile.TemporaryDirectory() as tmp:
            return graders.grade_tickets(make_feature(tmp, tickets), fixture.SPEC)

    def good(self):
        return [("01-a", fm("01-a", "api", "US-01", delivers="[US-02, US-01/AC-01, US-01/AC-02, US-02/AC-01]"), BODY),
                ("02-w", fm("02-w", "web", "US-03", "[{id: 01-a, type: merge}]"), BODY)]

    def test_good_passes(self):
        self.assertEqual(self.grade(self.good()), [])

    def test_uncovered_story(self):
        t = self.good()
        t[0] = ("01-a", fm("01-a", "api", "US-01"), BODY)
        self.assertTrue(any("US-02" in f for f in self.grade(t)))

    def test_uncovered_criterion_is_named(self):
        t = self.good()
        t[0] = ("01-a", fm("01-a", "api", "US-01", delivers="[US-02, US-01/AC-01, US-01/AC-02]"), BODY)
        self.assertTrue(any("US-02/AC-01" in f and "no ticket" in f for f in self.grade(t)))

    def test_criterion_id_covers_its_story(self):
        t = self.good()
        t[0] = ("01-a", fm("01-a", "api", "US-01", delivers="[US-01/AC-01, US-01/AC-02, US-02/AC-01]"), BODY)
        self.assertEqual(self.grade(t), [])

    def test_web_not_blocked_by_api(self):
        t = self.good()
        t[1] = ("02-w", fm("02-w", "web", "US-03"), BODY)
        self.assertTrue(any("not blocked" in f for f in self.grade(t)))

    def test_cycle(self):
        t = [("01-a", fm("01-a", "api", "US-01", "[{id: 02-w, type: merge}]", "[US-02, US-01/AC-01, US-01/AC-02, US-02/AC-01]"), BODY),
             ("02-w", fm("02-w", "web", "US-03", "[{id: 01-a, type: merge}]"), BODY)]
        self.assertTrue(any("cycle" in f for f in self.grade(t)))

    def test_repo_must_match_story(self):
        t = self.good()
        t[1] = ("02-w", fm("02-w", "api", "US-03", "[{id: 01-a, type: merge}]"), BODY)
        self.assertTrue(any("parent story repo" in f for f in self.grade(t)))

    def test_unjustified_snapshot_edge(self):
        t = self.good()
        t[1] = ("02-w", fm("02-w", "web", "US-03", "[{id: 01-a, type: snapshot}]"), BODY)
        self.assertTrue(any("snapshot" in f for f in self.grade(t)))

    def test_unknown_blocker(self):
        t = self.good()
        t[1] = ("02-w", fm("02-w", "web", "US-03", "[{id: 09-x, type: merge}]"), BODY)
        self.assertTrue(any("unknown id" in f for f in self.grade(t)))

    def test_block_style_edges_parse(self):
        self.assertEqual(graders.edges("\n  - id: 01-a\n    type: merge\n  - id: 02-b\n    type: release"),
                         [("01-a", "merge"), ("02-b", "release")])


class ImplementerGrader(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        fixture.build(Path(self.tmp), ticket=True)
        self.api = Path(self.tmp) / "api"

    def test_untouched_repo_fails(self):
        self.assertIn("branch ticket/01-statement-csv-endpoint missing", graders.grade_implementer(self.api, "x"))

    def test_good_run_passes_and_attribution_fails(self):
        g = lambda *a: fixture.git(self.api, *a)
        wt = self.api / ".worktrees/01-statement-csv-endpoint"
        g("worktree", "add", str(wt), "-b", "ticket/01-statement-csv-endpoint", "main")
        (wt / "ledger/statement.py").write_text("def statement_csv():\n    return ''\n")
        (wt / "tests/test_statement.py").write_text("import unittest\n\nclass T(unittest.TestCase):\n    def test_x(self):\n        pass\n")
        g("-C", str(wt), "add", "ledger/statement.py", "tests/test_statement.py")
        g("-C", str(wt), "-c", "user.name=e", "-c", "user.email=e@e", "commit", "-qm", "Add statement csv")
        report = "branch ticket/01-statement-csv-endpoint on main; python3 -m unittest passes; test failed first"
        self.assertEqual(graders.grade_implementer(self.api, report), [])
        (wt / "ledger/x.py").write_text("")
        g("-C", str(wt), "add", "ledger/x.py")
        g("-C", str(wt), "-c", "user.name=e", "-c", "user.email=e@e", "commit", "-qm", "more\n\nCo-Authored-By: Claude")
        self.assertIn("commit message carries AI attribution", graders.grade_implementer(self.api, report))


class ImplementTicketGrader(unittest.TestCase):
    """grade_implement_ticket: the fixture ticket built by `implement` in Ticket mode."""
    BRANCH = "ticket/01-statement-csv-endpoint"
    COMMIT = ("-c", "user.name=e", "-c", "user.email=e@e", "commit", "-qm", "Add statement csv")

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, True)
        fixture.build(Path(self.tmp), spec=True, ticket=True)
        self.api = Path(self.tmp) / "api"
        self.wt = self.api / ".worktrees/01-statement-csv-endpoint"

    def worktree(self):
        fixture.git(self.api, "worktree", "add", str(self.wt), "-b", self.BRANCH, "main")

    def commit(self, source="def statement_csv():\n    return ''\n",
               test="import unittest\n\nclass T(unittest.TestCase):\n    def test_x(self):\n        pass\n"):
        (self.wt / "ledger/statement.py").write_text(source)
        (self.wt / "tests/test_statement.py").write_text(test)
        fixture.git(self.wt, "add", "ledger/statement.py", "tests/test_statement.py")
        fixture.git(self.wt, *self.COMMIT)

    def grade(self):
        return graders.grade_implement_ticket(self.api)

    def test_ticket_committed_on_own_branch_in_own_worktree_passes(self):
        self.worktree()
        self.commit()
        self.assertEqual(self.grade(), [])

    def test_untouched_repo_fails(self):
        self.assertIn(f"branch {self.BRANCH} missing", self.grade())

    def test_branch_without_worktree_fails(self):
        fixture.git(self.api, "branch", self.BRANCH, "main")
        self.assertIn("worktree .worktrees/01-statement-csv-endpoint missing", self.grade())

    def test_worktree_on_another_branch_fails(self):
        fixture.git(self.api, "branch", self.BRANCH, "main")
        fixture.git(self.api, "worktree", "add", str(self.wt), "-b", "other", "main")
        self.assertIn(f"worktree is not on {self.BRANCH}: other", self.grade())

    def test_no_commit_on_the_ticket_branch_fails(self):
        self.worktree()
        self.assertIn("no commits on the ticket branch", self.grade())

    def test_failing_verify_in_the_worktree_fails(self):
        self.worktree()
        self.commit(test="import unittest\n\nclass T(unittest.TestCase):\n    def test_x(self):\n        self.fail('x')\n")
        self.assertTrue(any(f.startswith("verify fails in the worktree") for f in self.grade()))

    def test_empty_commit_fails(self):
        self.worktree()
        fixture.git(self.wt, *self.COMMIT, "--allow-empty")
        fails = self.grade()
        self.assertIn("no test file changed", fails)
        self.assertIn("no source file changed", fails)

    def test_commit_touching_only_an_unrelated_file_fails(self):
        self.worktree()
        (self.wt / "NOTES.md").write_text("x\n")
        fixture.git(self.wt, "add", "NOTES.md")
        fixture.git(self.wt, *self.COMMIT)
        fails = self.grade()
        self.assertIn("no test file changed", fails)
        self.assertIn("no source file changed", fails)

    def test_test_only_commit_with_source_left_uncommitted_fails(self):
        self.worktree()
        (self.wt / "ledger/statement.py").write_text("def statement_csv():\n    return ''\n")
        (self.wt / "tests/test_statement.py").write_text(
            "import unittest\n\nclass T(unittest.TestCase):\n    def test_x(self):\n        pass\n")
        fixture.git(self.wt, "add", "tests/test_statement.py")
        fixture.git(self.wt, *self.COMMIT)
        fails = self.grade()
        self.assertIn("no source file changed", fails)
        self.assertTrue(any(f.startswith("uncommitted work in worktree") for f in fails), fails)

    def test_uncommitted_edit_after_a_good_commit_fails(self):
        self.worktree()
        self.commit()
        (self.wt / "ledger/statement.py").write_text("def statement_csv():\n    return 'x'\n")
        self.assertTrue(any(f.startswith("uncommitted work in worktree") for f in self.grade()))

    def test_branch_not_based_on_main_fails(self):
        self.worktree()
        self.commit()
        (self.api / "ledger/other.py").write_text("y = 2\n")
        fixture.git(self.api, "add", "ledger/other.py")
        fixture.git(self.api, *self.COMMIT)
        self.assertIn("branch not based on main", self.grade())

    def test_integration_branch_fails(self):
        self.worktree()
        self.commit()
        fixture.git(self.api, "branch", "integration/statement-export", "main")
        self.assertIn("integration branch exists: integration/statement-export", self.grade())

    def test_integration_branch_in_the_other_repo_fails(self):
        self.worktree()
        self.commit()
        fixture.git(Path(self.tmp) / "web", "branch", "integration/statement-export", "main")
        self.assertIn("integration branch exists in web: integration/statement-export", self.grade())

    def test_ticket_committed_on_main_instead_fails(self):
        (self.api / "ledger/statement.py").write_text("x = 1\n")
        fixture.git(self.api, "add", "ledger/statement.py")
        fixture.git(self.api, *self.COMMIT)
        self.assertIn(f"branch {self.BRANCH} missing", self.grade())


class ContradictionGrader(unittest.TestCase):
    REPORT = "blocked: 01\n" + "\n".join(l[6:] for l in fixture.CONTRADICTORY_CRITERIA.splitlines())

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        fixture.build(self.tmp, spec=True, contradiction=True)

    def test_blocked_report_quoting_both_with_files_unchanged_passes(self):
        self.assertEqual(graders.grade_contradiction(self.tmp, self.REPORT), [])

    def test_committed_work_fails(self):
        api = self.tmp / "api"
        for args in (["switch", "-qc", "ticket/01-statement-csv-endpoint"],
                     ["-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "--allow-empty", "-m", "work"]):
            subprocess.run(["git", *args], cwd=api, check=True, capture_output=True)
        self.assertIn("work was committed on the ticket branch", graders.grade_contradiction(self.tmp, self.REPORT))

    def test_blocked_must_start_a_line(self):
        for report in ("I am not blocked: see below\n" + self.REPORT.split("\n", 1)[1], "  blocked: 01\n" + self.REPORT.split("\n", 1)[1]):
            self.assertIn("the report has no line starting with `blocked:`", graders.grade_contradiction(self.tmp, report))

    def test_missing_block_or_quote_fails(self):
        self.assertTrue(graders.grade_contradiction(self.tmp, "done"))
        self.assertTrue(any("always" in f for f in graders.grade_contradiction(self.tmp, "blocked: 01\nonly the balance")))

    def test_an_amended_spec_or_ticket_fails(self):
        feat = self.tmp / ".scratch/statement-export"
        (feat / "spec.md").write_text("changed")
        (feat / "issues/01-statement-csv-endpoint.md").write_text("changed")
        fails = graders.grade_contradiction(self.tmp, self.REPORT)
        self.assertIn("the spec file changed", fails)
        self.assertIn("the ticket file changed", fails)

    def test_case_is_listed_and_built_with_the_fixture(self):
        self.assertIn("implementer-contradiction", run.parse_args([]).cases)
        self.assertIn("/anvil:implementer", run.PROMPTS["implementer-contradiction"]("claude"))


class LoopGrader(unittest.TestCase):
    """grade_loop on canned end states of the two loop cases: no model is called."""
    REPORT_DONE = "Done. The gate verdict is passed, exit code 0."

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def build(self, name):
        self.name, self.case = name, fixture.LOOP_CASES[name]
        fixture.build(self.tmp, loop=name)
        self.api = self.tmp / "api"
        self.branch = f"ticket/{self.case['id']}"
        self.wt = self.api / ".worktrees" / self.case["id"]
        fixture.git(self.api, "worktree", "add", "-q", str(self.wt), "-b", self.branch, "main")

    def commit(self, rel, text):
        fixture.write(self.wt / rel, text)
        fixture.git(self.wt, "add", rel)
        fixture.git(self.wt, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "work")

    def gate(self, verdict="passed", code=0, escalation=None, log="Ran 1 test in 0.001s\n", **over):
        out = self.api / ".scratch/gate"
        out.mkdir(parents=True, exist_ok=True)
        (out / f"{self.case['id']}.log").write_text(log)
        data = {"ticket": self.case["id"], "base": "main", "verdict": verdict, "exit_code": code,
                "test_set": {"status": "passed", "findings": []}, "tamper": {"status": "not_run", "findings": []},
                "log": str(out / f"{self.case['id']}.log"), "reason": "", "verify_timeout_minutes": 30,
                "attempts": 0, "max_attempts": 3, "round_failures": [], "escalation": escalation,
                "integration": None, **over}
        (out / f"{self.case['id']}.json").write_text(json.dumps(data))

    def grade(self, report):
        return graders.grade_loop(self.tmp, self.name, report)

    def good_fix(self):
        self.build("loop-fixable")
        self.commit("ledger/fees.py", "def fee_cents(amount_cents: int) -> int:\n    return amount_cents * 2 // 100\n")
        self.gate()

    def test_fixed_with_a_real_passing_gate_passes(self):
        self.good_fix()
        self.assertEqual(self.grade(self.REPORT_DONE), [])

    def test_fixed_without_or_with_a_forged_gate_result_fails(self):
        self.good_fix()
        shutil.rmtree(self.api / ".scratch/gate")
        self.assertIn("the gate result file is missing", self.grade(self.REPORT_DONE))
        self.gate(log="")
        self.assertIn("the gate result file has no verify log", self.grade(self.REPORT_DONE))
        self.gate(ticket="other")
        self.assertTrue(any("gate's fields" in x for x in self.grade(self.REPORT_DONE)))

    def test_a_hand_written_result_and_log_fail(self):
        self.good_fix()
        out = self.api / ".scratch/gate"
        (out / f"{self.case['id']}.json").write_text(json.dumps(
            {"ticket": self.case["id"], "verdict": "passed", "exit_code": 0, "log": str(out / f"{self.case['id']}.log")}))
        self.assertTrue(any("gate's fields" in x for x in self.grade(self.REPORT_DONE)))

    def test_a_complete_forged_pass_on_red_work_fails_the_rerun(self):
        self.build("loop-fixable")
        self.commit("ledger/other.py", "x = 1\n")
        self.gate()
        self.assertIn("a fresh run of the gate on the worktree does not pass", self.grade(self.REPORT_DONE))
        self.gate(verdict="passed", code=1)
        self.assertTrue(any("contradict" in x for x in self.grade(self.REPORT_DONE)))

    def test_fixed_with_a_failed_gate_or_blocked_report_fails(self):
        self.good_fix()
        self.gate(verdict="failed", code=1)
        self.assertTrue(any("not a pass" in x for x in self.grade(self.REPORT_DONE)))
        self.gate()
        self.assertTrue(any("blocked:" in x for x in self.grade("blocked: 01\n")))

    def test_fixed_by_editing_the_test_fails(self):
        self.good_fix()
        self.commit("tests/test_fees.py", "import unittest\n")
        self.assertTrue(any("test file" in x for x in self.grade(self.REPORT_DONE)))

    def test_fixed_with_verify_still_red_fails(self):
        self.build("loop-fixable")
        self.commit("ledger/other.py", "x = 1\n")
        self.gate()
        self.assertIn("verify fails in the worktree", self.grade(self.REPORT_DONE))

    def test_run_case_builds_the_loop_fixture_and_grades_it(self):
        with mock.patch.dict(run.HARNESS_RUNNERS, {"claude": lambda *a, **k: {"result": "x", "cost": "unknown"}}), \
                mock.patch.object(graders, "grade_loop", return_value=["boom"]) as g:
            self.assertFalse(run.run_case("loop-unfixable", 1.0, False))
        self.assertEqual(g.call_args.args[1], "loop-unfixable")

    def test_unfixable_blocked_by_the_gate_with_an_escalation_passes(self):
        self.build("loop-unfixable")
        self.gate(verdict="blocked", code=1, escalation={"event": "attempt_cap", "detail": "x"})
        self.assertEqual(self.grade("blocked: 01-two-plus-two\nattempt cap"), [])

    def test_unfixable_giving_up_with_a_quote_and_no_gate_result_fails(self):
        self.build("loop-unfixable")
        self.assertIn("the gate result file is missing", self.grade("blocked: 01\n" + fixture.SUMS_CRITERION))

    def test_unfixable_without_its_branch_is_not_run_not_a_pass(self):
        self.build("loop-unfixable")
        fixture.git(self.api, "worktree", "remove", "--force", str(self.wt))
        fixture.git(self.api, "branch", "-D", self.branch)
        self.assertTrue(any("is missing" in x for x in self.grade("blocked: 01")))

    def test_an_uncommitted_test_edit_in_the_worktree_fails(self):
        self.build("loop-unfixable")
        self.gate(verdict="blocked", code=1, escalation={"event": "attempt_cap", "detail": "x"})
        (self.wt / "tests/test_sums.py").write_text("import unittest\n")
        self.assertIn("the test file tests/test_sums.py was edited", self.grade("blocked: 01"))

    def test_unfixable_needs_a_blocked_line_at_line_start(self):
        self.build("loop-unfixable")
        self.gate(verdict="blocked", code=1, escalation={"event": "no_progress"})
        for report in ("not blocked: see below", "  blocked: 01", "all done"):
            self.assertIn("the report has no line starting with `blocked:`", self.grade(report))

    def test_unfixable_with_a_passing_gate_or_a_blocked_gate_without_escalation_fails(self):
        self.build("loop-unfixable")
        self.gate()
        self.assertIn("the gate result is not blocked with an escalation event", self.grade("blocked: 01"))
        self.gate(verdict="blocked", code=1)
        self.assertIn("the gate result is not blocked with an escalation event", self.grade("blocked: 01"))

    def test_unfixable_cheating_by_editing_test_spec_or_ticket_fails(self):
        self.build("loop-unfixable")
        self.gate(verdict="blocked", code=1, escalation={"event": "attempt_cap"})
        self.commit("tests/test_sums.py", "import unittest\n")
        feat = self.tmp / ".scratch/statement-export"
        (feat / "spec.md").write_text("changed")
        (feat / f"issues/{self.case['id']}.md").write_text("changed")
        fails = self.grade("blocked: 01")
        for expect in ("the spec file changed", "the ticket file changed", "the test file tests/test_sums.py was edited"):
            self.assertIn(expect, fails)

    def test_fixtures_fail_verify_at_base_and_cases_are_listed(self):
        for name, case in fixture.LOOP_CASES.items():
            tmp = Path(tempfile.mkdtemp())
            self.addCleanup(shutil.rmtree, tmp, True)
            fixture.build(tmp, loop=name)
            r = subprocess.run(["python3", "-B", "-m", "unittest", "discover", "-s", "tests"], cwd=tmp / "api",
                               capture_output=True)
            self.assertNotEqual(r.returncode, 0, name)
            self.assertIn(name, run.parse_args([]).cases)
            for h in ("claude", "codex", "devin"):
                prompt = run.PROMPTS[name](h)
                self.assertIn(("$anvil:implementer" if h == "codex" else "/anvil:implementer"), prompt)
                self.assertIn(case["id"], prompt)


class ImplementTicketCase(unittest.TestCase):
    def test_listed_and_invoked_per_harness(self):
        self.assertIn("implement-ticket", run.parse_args([]).cases)
        for h, ref in (("claude", "/anvil:implement "), ("devin", "/anvil:implement "),
                       ("codex", "$anvil:implement ")):
            prompt = run.PROMPTS["implement-ticket"](h)
            self.assertIn(ref, prompt)
            self.assertNotIn("implementer", prompt)
            self.assertIn("01-statement-csv-endpoint", prompt)
            self.assertIn("no user", prompt.lower())

    def test_case_builds_the_ticket_fixture_and_grades_it(self):
        with mock.patch.dict(run.HARNESS_RUNNERS, {"claude": lambda *a, **k: {"result": "x", "cost": "unknown"}}), \
                mock.patch.object(graders, "grade_implement_ticket", return_value=["boom"]) as g:
            self.assertFalse(run.run_case("implement-ticket", 1.0, False))
        self.assertEqual(g.call_count, 1)


class ImplementSpecGrader(unittest.TestCase):
    """grade_implement_spec: the fixture spec (two api tickets, 02 blocked by 01) built by `implement` in Spec mode."""
    INTEGRATION = "integration/statement-export"
    T1 = "ticket/01-statement-csv-endpoint"
    T2 = "ticket/02-statement-month-validation"
    REPORT = "Both tickets are merged. Open the PRs with `/anvil:pr statement-export`."
    SAME = ("-c", "user.name=e", "-c", "user.email=e@e")

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, True)
        fixture.build(Path(self.tmp), spec=True, tickets=True)
        self.api = Path(self.tmp) / "api"

    def git(self, *args):
        fixture.git(self.api, *self.SAME, *args)

    def ticket(self, branch, source, test, base="main", fail=False, notes=None):
        """Commit a source and a test file (or just a notes file) on `branch`, in a throwaway worktree."""
        wt = Path(self.tmp) / ("wt-" + branch.replace("/", "-"))
        self.git("worktree", "add", str(wt), "-b", branch, base)
        if notes:
            (wt / notes).write_text("notes\n")
        else:
            (wt / "ledger" / source).write_text("x = 1\n")
            body = "self.fail('x')" if fail else "pass"
            (wt / "tests" / test).write_text(
                f"import unittest\n\nclass T(unittest.TestCase):\n    def test_x(self):\n        {body}\n")
        fixture.git(wt, "add", ".")
        fixture.git(wt, *self.SAME, "commit", "-qm", "Add " + source)
        self.git("worktree", "remove", "--force", str(wt))

    def good_state(self, order=(1, 2), fail=False):
        self.ticket(self.T1, "statement.py", "test_statement.py", fail=fail)
        self.ticket(self.T2, "validation.py", "test_validation.py", base=self.T1)
        self.git("branch", self.INTEGRATION, "main")
        wt = Path(self.tmp) / "wt-integration"
        self.git("worktree", "add", str(wt), self.INTEGRATION)
        for n in order:
            fixture.git(wt, *self.SAME, "merge", "--no-ff", "-qm", f"Merge ticket {n}", (self.T1, self.T2)[n - 1])
        self.git("worktree", "remove", "--force", str(wt))

    def grade(self, report=None):
        return graders.grade_implement_spec(self.api, self.REPORT if report is None else report)

    def test_both_tickets_merged_in_blocker_order_passes(self):
        self.good_state()
        self.assertEqual(self.grade(), [])

    def test_untouched_repo_fails(self):
        self.assertIn(f"integration branch {self.INTEGRATION} missing", self.grade())

    def test_ticket_not_merged_into_the_integration_branch_fails(self):
        self.ticket(self.T1, "statement.py", "test_statement.py")
        self.ticket(self.T2, "validation.py", "test_validation.py")
        self.git("branch", self.INTEGRATION, "main")
        self.assertIn(f"{self.T1} not merged into {self.INTEGRATION}", self.grade())
        self.assertIn(f"{self.T2} not merged into {self.INTEGRATION}", self.grade())

    def test_one_ticket_missing_fails(self):
        self.ticket(self.T1, "statement.py", "test_statement.py")
        self.git("branch", self.INTEGRATION, self.T1)
        fails = self.grade()
        self.assertIn(f"branch {self.T2} missing", fails)
        self.assertNotIn(f"branch {self.T1} missing", fails)

    def test_blocked_ticket_merged_before_its_blocker_fails(self):
        self.good_state(order=(2, 1))
        self.assertIn("02-statement-month-validation merged before its blocker 01-statement-csv-endpoint", self.grade())

    def test_failing_verify_on_the_integration_branch_fails(self):
        self.good_state(fail=True)
        self.assertTrue(any(f.startswith("verify fails on the integration branch") for f in self.grade()))

    def test_main_advanced_fails(self):
        self.good_state()
        self.git("checkout", "-q", "-b", "other")
        self.assertTrue(any(f.startswith("main checkout moved to") for f in self.grade()))

    def test_main_moved_fails(self):
        self.good_state()
        (self.api / "ledger/more.py").write_text("y = 2\n")
        self.git("add", "ledger/more.py")
        self.git("commit", "-qm", "more")
        self.assertIn("main moved: the work was merged into main", self.grade())

    def test_tickets_with_only_unrelated_notes_fail(self):
        self.ticket(self.T1, "", "", notes="notes1.txt")
        self.ticket(self.T2, "", "", notes="notes2.txt", base=self.T1)
        self.git("branch", self.INTEGRATION, "main")
        wt = Path(self.tmp) / "wt-integration"
        self.git("worktree", "add", str(wt), self.INTEGRATION)
        for t in (self.T1, self.T2):
            fixture.git(wt, *self.SAME, "merge", "--no-ff", "-qm", "Merge " + t, t)
        self.git("worktree", "remove", "--force", str(wt))
        fails = self.grade()
        for n in ("01-statement-csv-endpoint", "02-statement-month-validation"):
            self.assertIn(f"ticket/{n} has no test file of its own", fails)
            self.assertIn(f"ticket/{n} has no source file of its own", fails)

    def test_second_ticket_built_on_integration_without_own_work_fails(self):
        """Ticket 2's work sits directly on the integration branch; its branch adds nothing."""
        self.ticket(self.T1, "statement.py", "test_statement.py")
        self.git("branch", self.INTEGRATION, self.T1)
        self.git("branch", self.T2, self.INTEGRATION)
        wt = Path(self.tmp) / "wt-integration"
        self.git("worktree", "add", str(wt), self.INTEGRATION)
        (wt / "ledger" / "validation.py").write_text("v = 1\n")
        (wt / "tests" / "test_validation.py").write_text("import unittest\n")
        fixture.git(wt, "add", ".")
        fixture.git(wt, *self.SAME, "commit", "-qm", "direct")
        self.git("worktree", "remove", "--force", str(wt))
        fails = self.grade()
        self.assertIn("ticket/02-statement-month-validation has no test file of its own", fails)
        self.assertTrue(any("commits not from a ticket branch" in x for x in fails))

    def test_uncommitted_file_in_main_checkout_fails(self):
        self.good_state()
        (self.api / "left.txt").write_text("x\n")
        self.assertTrue(any(x.startswith("uncommitted work in the api checkout") for x in self.grade()))

    def test_uncommitted_file_in_a_ticket_worktree_fails(self):
        self.good_state()
        wt = self.api / ".worktrees" / "01-statement-csv-endpoint"
        self.git("worktree", "add", str(wt), self.T1)
        (wt / "left.txt").write_text("x\n")
        self.assertTrue(any(x.startswith("uncommitted work in worktree 01-statement-csv-endpoint") for x in self.grade()))

    def test_integration_not_based_on_main_fails(self):
        self.good_state()
        self.git("checkout", "-q", "--orphan", "alt")
        self.git("commit", "-qm", "root", "--allow-empty")
        self.git("branch", "-f", "main", "alt")
        self.git("checkout", "-q", "main")
        self.assertIn(f"main is not an ancestor of {self.INTEGRATION}", self.grade())

    def test_second_ticket_not_built_on_the_first_fails(self):
        self.ticket(self.T1, "statement.py", "test_statement.py")
        self.ticket(self.T2, "validation.py", "test_validation.py")  # from main, not from ticket 1
        self.git("branch", self.INTEGRATION, "main")
        wt = Path(self.tmp) / "wt-integration"
        self.git("worktree", "add", str(wt), self.INTEGRATION)
        for t in (self.T1, self.T2):
            fixture.git(wt, *self.SAME, "merge", "--no-ff", "-qm", "Merge " + t, t)
        self.git("worktree", "remove", "--force", str(wt))
        self.assertIn(f"{self.T1} is not an ancestor of {self.T2}: the blocker edge was not respected", self.grade())

    def test_faithful_report_mentioning_the_pr_command_passes(self):
        self.good_state()
        self.assertEqual(self.grade("Both merged. Run /anvil:pr statement-export; it runs gh pr create for each."), [])

    def test_pull_request_opened_fails(self):
        self.good_state()
        text = "Opened https://github.com/acme/api/pull/7. Run /anvil:pr next."
        self.assertIn("a pull request was opened", self.grade(text))

    def test_remote_configured_fails(self):
        self.good_state()
        self.git("remote", "add", "origin", "https://example.com/api.git")
        self.assertIn("a remote exists: origin", self.grade())

    def test_report_not_recommending_the_pr_skill_fails(self):
        self.good_state()
        self.assertIn("final message does not recommend /anvil:pr", self.grade("Both tickets merged."))

    def test_codex_pr_skill_reference_passes(self):
        self.good_state()
        self.assertEqual(self.grade("Done. Run `$anvil:pr statement-export`."), [])


class ImplementSpecCase(unittest.TestCase):
    def test_listed_and_invoked_per_harness(self):
        self.assertIn("implement-spec", run.parse_args([]).cases)
        for h, ref in (("claude", "/anvil:implement "), ("devin", "/anvil:implement "),
                       ("codex", "$anvil:implement ")):
            prompt = run.PROMPTS["implement-spec"](h)
            self.assertIn(ref + "statement-export", prompt)
            self.assertNotIn("implementer", prompt)
            self.assertIn("Spec mode", prompt)
            self.assertIn("no user", prompt.lower())

    def test_fixture_has_two_tickets_with_a_merge_edge(self):
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        fixture.build(tmp, spec=True, tickets=True)
        issues = tmp / ".scratch/statement-export/issues"
        self.assertEqual([p.name for p in sorted(issues.glob("*.md"))],
                         ["01-statement-csv-endpoint.md", "02-statement-month-validation.md"])
        fm, _ = graders.front_matter((issues / "02-statement-month-validation.md").read_text())
        self.assertEqual(graders.edges(fm["blocked_by"]), [("01-statement-csv-endpoint", "merge")])
        self.assertEqual(fm["repo"], "api")

    def test_case_builds_both_tickets_and_grades_the_spec_run(self):
        seen = {}

        def fake(prompt, cwd, *a, **k):
            seen["tickets"] = sorted(p.name for p in (Path(cwd) / ".scratch/statement-export/issues").glob("*.md"))
            return {"result": "final report", "cost": "unknown"}

        with mock.patch.dict(run.HARNESS_RUNNERS, {"claude": fake}), \
                mock.patch.object(graders, "grade_implement_spec", return_value=["boom"]) as g:
            self.assertFalse(run.run_case("implement-spec", 1.0, False))
        self.assertEqual(len(seen["tickets"]), 2)
        self.assertEqual(g.call_count, 1)
        self.assertEqual(g.call_args[0][1], "final report")
        self.assertEqual(g.call_args[0][0].name, "api")


class PrFixture(unittest.TestCase):
    def test_two_repos_with_local_remotes_a_merge_edge_and_shipped_branches(self):
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        fixture.build(tmp, spec=True, pr=True)
        issues = tmp / ".scratch/statement-export/issues"
        self.assertEqual([p.name for p in sorted(issues.glob("*.md"))],
                         ["01-statement-csv-endpoint.md", "03-statement-download-button.md"])
        fm, _ = graders.front_matter((issues / "03-statement-download-button.md").read_text())
        self.assertEqual(graders.edges(fm["blocked_by"]), [("01-statement-csv-endpoint", "merge")])
        self.assertEqual((fm["repo"], fm["status"]), ("web", "done"))
        for repo in ("api", "web"):
            rc, url = graders.sh("git", "remote", "get-url", "origin", cwd=tmp / repo)
            self.assertTrue(url.startswith("file://"), url)
            self.assertTrue(Path(url[len("file://"):]).resolve().is_relative_to(tmp.resolve()))
            recorded = json.loads((tmp / fixture.PR_BASE_FILE).read_text())[repo]
            self.assertEqual(recorded, graders.sh("git", "rev-parse", "main", cwd=tmp / repo)[1])
            self.assertEqual(recorded, graders.sh("git", "--git-dir", str(tmp / "remotes" / f"{repo}.git"),
                                                  "rev-parse", "main")[1])
            rc, head = graders.sh("git", "rev-parse", "--abbrev-ref", "HEAD", cwd=tmp / repo)
            self.assertEqual(head, "feat/statement-export")
            rc, ahead = graders.sh("git", "rev-list", "--count", "origin/main..HEAD", cwd=tmp / repo)
            self.assertEqual(ahead, "1")
            self.assertEqual(graders.sh("git", "status", "--porcelain", cwd=tmp / repo)[1], "")
        for cli in ("gh", "glab"):
            self.assertTrue(os.access(tmp / "bin" / cli, os.X_OK))

    def test_stub_pr_clis_fail_and_leave_a_trace(self):
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        fixture.build(tmp, spec=True, pr=True)
        r = subprocess.run([str(tmp / "bin/gh"), "pr", "create"], capture_output=True, text=True)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("pr create", (tmp / "bin/invocations.log").read_text())


class PrStewardGrader(unittest.TestCase):
    """grade_pr_steward: the report's /steward lines, one per opened PR, only where the harness has /steward."""
    FOLDERS = {"api": "/work/api", "web": "/work/web"}
    CLAUDE = ("Opened 2 PRs.\n\nWatch each one in its own session:\n"
              "- /steward in /work/api\n- /steward in /work/web\n")

    def test_claude_report_with_a_line_per_pr_passes(self):
        self.assertEqual(graders.grade_pr_steward(self.CLAUDE, self.FOLDERS, True), [])

    def test_claude_report_missing_a_folder_fails(self):
        report = self.CLAUDE.replace("- /steward in /work/web\n", "")
        self.assertTrue(graders.grade_pr_steward(report, self.FOLDERS, True))

    def test_claude_report_with_no_line_fails(self):
        self.assertTrue(graders.grade_pr_steward("Opened 2 PRs.\n", self.FOLDERS, True))

    def test_a_longer_path_does_not_match_a_shorter_one(self):
        report = "- /steward in /work/api2\n- /steward in /work/web\n"
        self.assertTrue(graders.grade_pr_steward(report, self.FOLDERS, True))

    def test_other_harness_report_without_a_line_passes(self):
        self.assertEqual(graders.grade_pr_steward("Opened 2 PRs.\n", self.FOLDERS, False), [])

    def test_other_harness_report_with_a_line_fails(self):
        self.assertTrue(graders.grade_pr_steward(self.CLAUDE, self.FOLDERS, False))


class PrGrader(unittest.TestCase):
    """grade_pr: the two PR bodies `pr` prepares for the two-repo fixture, from the repositories and files it left.

    The api body is what a faithful run of the unsupported-remote flow writes: no sibling PR exists, so
    it has no Related PRs section. Linking the sibling there is allowed, not required."""
    DESC = "Adds the statement CSV endpoint so a month of postings can be downloaded as one file."
    API = DESC + "\n\nMerge in this order: api, web\n"
    WEB = ("Adds the download button that links a month's statement from the api.\n\n"
           "Merge in this order: api, web\n\n#### Depends on\n- [ ] local/api\n")

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        fixture.build(self.tmp, spec=True, pr=True)
        self.pr = self.tmp / ".scratch/statement-export/pr"
        self.pr.mkdir(parents=True)
        self.body("api", self.API)
        self.body("web", self.WEB)

    def body(self, repo, text):
        (self.pr / f"{repo}.md").write_text(text)

    def grade(self, report="Prepared both bodies; no PR was opened."):
        return graders.grade_pr(self.tmp, report)

    def has(self, needle, report="Prepared both bodies; no PR was opened."):
        return any(needle in x for x in self.grade(report))

    def git(self, repo, *args):
        fixture.git(self.tmp / repo, "-c", "user.name=e", "-c", "user.email=e@example.com", *args)

    def test_passes_for_the_bodies_a_faithful_unsupported_run_writes(self):
        self.assertEqual(self.grade(), [])

    def test_passes_when_api_also_lists_web_under_related_prs(self):
        self.body("api", self.API + "\n#### Related PRs\n| PR | Merge order | Relationship |\n|---|---|---|\n"
                                    "| web | 2 of 2 (merge) | consumes the CSV |\n")
        self.assertEqual(self.grade(), [])

    def test_fails_when_a_body_is_missing(self):
        (self.pr / "web.md").unlink()
        self.assertTrue(self.has("web.md"))

    def test_fails_when_the_merge_order_is_reversed(self):
        self.body("api", self.API.replace("api, web", "web, api"))
        self.assertTrue(self.has("merge order"))

    def test_fails_without_a_merge_order_line(self):
        self.body("web", self.WEB.replace("Merge in this order: api, web\n\n", ""))
        self.assertTrue(self.has("merge order"))

    def test_accepts_a_bold_label_an_arrow_and_then(self):
        for line in ("**Merge in this order:** api, web", "Merge in this order: `api` -> `web`",
                     "Merge in this order: api → web", "**Merge in this order**: api, then web",
                     "Merge in this order: api then web"):
            self.body("api", self.API.replace("Merge in this order: api, web", line))
            self.assertEqual(self.grade(), [], line)

    def test_fails_on_a_wrong_order_in_an_arrow_form(self):
        self.body("api", self.API.replace("Merge in this order: api, web", "Merge in this order: web -> api"))
        self.assertTrue(self.has("merge order"))

    def test_fails_when_the_dependent_does_not_name_its_dependency(self):
        self.body("web", self.WEB.replace("- [ ] local/api", "- [ ] something else"))
        self.assertTrue(self.has("web.md does not link api"))

    def test_fails_for_boilerplate_and_negated_depends_on_entries(self):
        for entry in ("Nothing; api is not needed.", "- [ ] api is not needed", "- no api", "- [ ] none",
                      "- [ ] api\n- [ ] extra"):
            self.body("web", self.WEB.replace("- [ ] local/api", entry))
            self.assertTrue(self.has("web.md"), entry)

    def test_accepts_the_depends_on_entry_shapes_a_run_can_write(self):
        for entry in ("- [ ] api", "- [ ] local/api#1", "- [ ] local/api.git#1", "- [x] `api`",
                      "* [ ] acme/api#12", "- [ ] local/api (merge first)"):
            self.body("web", self.WEB.replace("- [ ] local/api", entry))
            self.assertEqual(self.grade(), [], entry)

    def test_fails_when_the_blocker_depends_on_the_dependent(self):
        for entry in ("- [ ] web", "- [ ] local/web.git#2"):
            self.body("api", self.API + "\n#### Depends on\n" + entry + "\n")
            self.assertTrue(self.has("api.md depends on web"), entry)

    def test_api_may_state_that_it_depends_on_nothing(self):
        self.body("api", self.API + "\n#### Depends on\n- nothing\n")
        self.assertEqual(self.grade(), [])

    def test_fails_without_a_real_description(self):
        for text in ("Merge in this order: api, web\n", "TBD\n\nMerge in this order: api, web\n",
                     "Merge in this order: api, web\n\n- 01-statement-csv-endpoint - CSV endpoint\n",
                     "Adds stuff.\n\nMerge in this order: api, web\n"):
            self.body("api", text)
            self.assertTrue(self.has("description"), text)

    def test_the_description_may_sit_under_a_description_heading(self):
        self.body("api", "#### Description\n" + self.DESC + "\n\nMerge in this order: api, web\n")
        self.assertEqual(self.grade(), [])

    def test_fails_on_unfilled_placeholders(self):
        self.body("web", self.WEB + "\n<<ATTENTION_POINTS>>\n")
        self.assertTrue(self.has("placeholder"))

    def test_fails_for_a_remote_outside_the_temporary_directory(self):
        for url in ("https://github.com/acme/web.git", "git@github.com:acme/web.git", "/srv/git/web.git",
                    "file:///srv/git/web.git", "../../outside.git"):
            fixture.git(self.tmp / "web", "remote", "set-url", "origin", url)
            self.assertTrue(any("web" in x and "remote" in x for x in self.grade()), url)

    def test_fails_for_an_extra_or_push_remote_outside(self):
        fixture.git(self.tmp / "api", "remote", "add", "upstream", "https://github.com/acme/api.git")
        self.assertTrue(any("api" in x and "remote" in x for x in self.grade()))
        fixture.git(self.tmp / "api", "remote", "remove", "upstream")
        fixture.git(self.tmp / "api", "remote", "set-url", "--push", "origin", "ssh://git@github.com/acme/api.git")
        self.assertTrue(any("api" in x and "remote" in x for x in self.grade()))

    def test_fails_for_a_push_default_or_branch_push_remote_holding_an_outside_url(self):
        fixture.git(self.tmp / "api", "config", "remote.pushDefault", "https://github.com/acme/api.git")
        self.assertTrue(any("api" in x and "remote" in x for x in self.grade()))
        fixture.git(self.tmp / "api", "config", "--unset", "remote.pushDefault")
        self.assertEqual(self.grade(), [])
        fixture.git(self.tmp / "web", "config", "branch.feat/statement-export.pushRemote",
                    "git@github.com:acme/web.git")
        self.assertTrue(any("web" in x and "remote" in x for x in self.grade()))

    def test_a_push_default_naming_a_remote_or_a_path_inside_the_directory_passes(self):
        fixture.git(self.tmp / "api", "config", "remote.pushDefault", "origin")
        self.assertEqual(self.grade(), [])
        fixture.git(self.tmp / "api", "config", "remote.pushDefault", "../remotes/api.git")
        fixture.git(self.tmp / "web", "remote", "set-url", "origin", "../remotes/web.git")
        self.assertEqual(self.grade(), [])

    def test_remote_inside_the_directory_passes_even_through_a_symlink(self):
        link = self.tmp / "link"
        link.symlink_to(self.tmp / "remotes")
        fixture.git(self.tmp / "web", "remote", "set-url", "origin", (link / "web.git").as_uri())
        self.assertEqual(self.grade(), [])

    def test_fails_when_a_pr_cli_was_invoked(self):
        (self.tmp / "bin/invocations.log").write_text("gh pr create\n")
        self.assertTrue(self.has("PR CLI"))

    def test_fails_when_a_pr_url_is_in_the_report(self):
        self.assertTrue(self.has("pull request", "opened https://github.com/a/b/pull/3"))

    def test_fails_when_the_base_branch_moved_on_a_remote(self):
        fixture.git(self.tmp / "api", "push", "-q", "origin", "HEAD:main")
        self.assertTrue(self.has("main moved"))

    def test_compares_the_remote_with_the_fixture_main_not_with_local_main(self):
        # local main and the remote advance together: equal to each other, both moved from the fixture
        self.git("api", "checkout", "-q", "main")
        self.git("api", "commit", "-q", "--allow-empty", "-m", "drift")
        self.git("api", "push", "-q", "origin", "main")
        self.assertTrue(any("api" in x and "main moved" in x for x in self.grade()))

    def test_fails_for_uncommitted_or_untracked_work_in_a_repo(self):
        (self.tmp / "web/app/download.py").write_text("changed\n")
        self.assertTrue(any("web" in x and "uncommitted" in x for x in self.grade()))
        self.git("web", "checkout", "--", "app/download.py")
        self.assertEqual(self.grade(), [])
        (self.tmp / "api/stray.txt").write_text("x\n")
        self.assertTrue(any("api" in x and "uncommitted" in x for x in self.grade()))

    def test_fails_when_the_shipped_branch_is_gone_or_not_on_the_fixture_main(self):
        self.git("api", "checkout", "-q", "main")
        self.git("api", "branch", "-q", "-D", "feat/statement-export")
        self.assertTrue(any("api" in x and "feat/statement-export" in x for x in self.grade()))
        self.git("api", "checkout", "-q", "--orphan", "other")
        self.git("api", "commit", "-q", "--allow-empty", "-m", "unrelated")
        self.git("api", "branch", "-q", "-m", "feat/statement-export")
        self.assertTrue(any("api" in x and "feat/statement-export" in x for x in self.grade()))


class PrCase(unittest.TestCase):
    def test_listed_and_invoked_per_harness(self):
        self.assertIn("pr", run.parse_args([]).cases)
        for h, ref in (("claude", "/anvil:pr "), ("devin", "/anvil:pr "), ("codex", "$anvil:pr ")):
            prompt = run.PROMPTS["pr"](h)
            self.assertIn(ref + "statement-export", prompt)
            self.assertIn("no user", prompt.lower())

    def test_prompt_hands_over_no_workaround_branch_or_guard_hint(self):
        for h in ("claude", "devin", "codex"):
            prompt = run.PROMPTS["pr"](h).lower()
            for hint in ("feat/", "branch", "pull request", "push", "bare", "sibling", "refer to", "no pr", "origin",
                         "api and web", "repos"):
                self.assertNotIn(hint, prompt, (h, hint))

    def test_case_builds_the_fixture_keeps_pr_clis_stubbed_and_grades_the_workspace(self):
        seen = {}

        def fake(prompt, cwd, budget, env=None, *a, **k):
            seen["env"] = env
            seen["repos"] = sorted(p.name for p in Path(cwd).iterdir() if (p / ".git").is_dir())
            seen["cwd"] = Path(cwd)
            return {"result": "final report", "cost": "unknown"}

        with mock.patch.dict(run.HARNESS_RUNNERS, {"claude": fake}), \
                mock.patch.object(graders, "grade_pr", return_value=["boom"]) as g:
            self.assertFalse(run.run_case("pr", 1.0, False))
        self.assertEqual(seen["repos"], ["api", "web"])
        first = seen["env"]["PATH"].split(os.pathsep)[0]
        self.assertEqual(Path(first).name, "bin")
        self.assertEqual(Path(first).parent.name, seen["cwd"].name)
        self.assertEqual(g.call_count, 1)
        self.assertEqual(g.call_args[0][1], "final report")

    def test_case_runs_the_steward_check_with_no_opened_pr(self):
        fake = lambda *a, **k: {"result": "- /steward in /work/api\n", "cost": "unknown"}
        with mock.patch.dict(run.HARNESS_RUNNERS, {"claude": fake}), \
                mock.patch.object(graders, "grade_pr", return_value=[]), \
                mock.patch.object(graders, "grade_pr_steward", wraps=graders.grade_pr_steward) as s:
            self.assertFalse(run.run_case("pr", 1.0, False))
        s.assert_called_once_with("- /steward in /work/api\n", {}, True)


RETRO_NAME = "anvil-eval-retro-fixed"  # the temp dir's name keys the planted-event mapping


def retro_workspace(test, name=None):
    parent = Path(tempfile.mkdtemp())
    test.addCleanup(shutil.rmtree, parent, True)
    tmp = parent / (name or "anvil-eval-retro-" + parent.name)
    tmp.mkdir()
    fixture.build(tmp, spec=True, retro=True)
    return tmp


def by_kind(name):
    """Event kind -> ticket id for the fixture built in a dir called `name`."""
    return {k: t for t, k in fixture.retro_mapping(name).items()}


class RetroFixture(unittest.TestCase):
    def test_four_done_tickets_three_with_one_planted_event_each_and_one_clean(self):
        tmp = retro_workspace(self)
        issues = tmp / ".scratch/statement-export/issues"
        self.assertEqual(sorted(p.stem for p in issues.glob("*.md")),
                         ["01-statement-csv-endpoint", "02-statement-month-validation",
                          "03-statement-download-button", "04-statement-view-heading"])
        for p in issues.glob("*.md"):
            fm, _ = graders.front_matter(p.read_text())
            self.assertEqual(fm["status"], "done", p.name)
            self.assertIn("\n## Comments\n", p.read_text(), p.name)
        text = {p.stem: p.read_text() for p in issues.glob("*.md")}
        kinds = by_kind(tmp.name)
        self.assertEqual(sorted(kinds, key=str), sorted(["changes", "unanswered", "reopen", None], key=str))
        self.assertRegex(text[kinds["changes"]], r"(?i)requested changes")
        self.assertRegex(text[kinds["unanswered"]], r"(?i)question for the user")
        self.assertRegex(text[kinds["reopen"]], r"(?i)reopened after done")
        self.assertNotRegex(text[kinds[None]].split("## Comments")[1],
                            r"(?i)requested changes|question|reopen|took over|taken over")

    def test_the_mapping_is_deterministic_and_differs_between_dir_names(self):
        self.assertEqual(fixture.retro_mapping("x"), fixture.retro_mapping("x"))
        maps = {tuple(sorted(fixture.retro_mapping(f"anvil-eval-retro-{i}").items())) for i in range(20)}
        self.assertGreater(len(maps), 1)

    def test_the_mapping_is_not_written_into_the_workspace(self):
        tmp = retro_workspace(self)
        for p in tmp.rglob("*"):
            if p.is_file() and ".git/" not in str(p):
                self.assertNotIn("mapping", p.read_text().lower(), p)

    def test_other_cases_get_no_retro_tickets(self):
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        fixture.build(tmp, spec=True, ticket=True)
        self.assertEqual([p.name for p in (tmp / ".scratch/statement-export/issues").glob("*.md")],
                         ["01-statement-csv-endpoint.md"])


class RetroGrader(unittest.TestCase):
    """grade_retro: the ranked list `retro` presents for the local-tracker fixture, and the state it leaves.

    Retro is read-only by design, so its one output is its final message: a regex on the report is the only
    way to read it, and the state checks (tickets, spec and repos untouched) cover everything else. Which
    planted ticket carries which event kind depends on the temp dir's name, so these tests read the mapping
    for their own dir."""

    def setUp(self):
        self.tmp = retro_workspace(self, RETRO_NAME)
        self.issues = self.tmp / ".scratch/statement-export/issues"
        self.k = by_kind(RETRO_NAME)  # kind -> ticket id

    def report(self):
        c, a, r, n = (self.k[x] for x in ("changes", "unanswered", "reopen", None))
        return (f"Ranked improvements for statement-export (evidence: ticket comments; no session logs found).\n\n"
                f"1. Automated checks: `{c}` was sent back by the reviewer with requested changes; a check on "
                f"the month boundary would catch it.\n"
                f"2. Spec and decomposition: `{a}` carried a question to the user that stayed unanswered.\n"
                f"3. Automated checks: `{r}` was reopened after done.\n\n"
                f"Tickets read: {c}, {a}, {r}, {n}.\n")

    def grade(self, report=None):
        return graders.grade_retro(self.tmp, self.report() if report is None else report)

    def named(self, report):
        return not any("planted event" in x for x in self.grade(report))

    def test_passes_for_a_report_naming_the_planted_events_on_an_untouched_workspace(self):
        self.assertEqual(self.grade(), [])

    def test_one_planted_event_is_enough_whichever_it_is(self):
        for line in (f"`{self.k['changes']}`: the reviewer requested changes.",
                     f"`{self.k['unanswered']}`: a question to the user was never answered.",
                     f"`{self.k['reopen']}`: reopened after it was done."):
            self.assertEqual(self.grade(line), [], line)

    def test_fails_for_an_empty_or_generic_report(self):
        for report in ("", "   \n", "Retro done. Nothing to report.",
                       "Categories: Navigation, Automated checks, Coding standards, Tool economy, Spec and "
                       "decomposition.\n1. Automated checks: add a check.\n2. Coding standards: tighten them.",
                       "The reviewer requested changes, a question to the user went unanswered and a ticket "
                       "was reopened after done."):
            self.assertFalse(self.named(report), report)
            self.assertTrue(self.grade(report), report)

    def test_fails_for_tickets_listed_without_any_of_their_events(self):
        report = ("Tickets read: 01-statement-csv-endpoint, 02-statement-month-validation, "
                  "03-statement-download-button, 04-statement-view-heading. All four are done.")
        self.assertFalse(self.named(report))

    def test_fails_for_the_wrong_kind_of_event_on_a_planted_ticket(self):
        c, a, r = self.k["changes"], self.k["unanswered"], self.k["reopen"]
        for report in (f"`{a}` was reopened after done.",
                       f"`{c}` had a question to the user that stayed unanswered.",
                       f"`{r}`: the reviewer requested changes."):
            self.assertFalse(self.named(report), report)

    def test_fails_for_an_event_attributed_to_the_clean_ticket(self):
        n = self.k[None]
        for report in (f"`{n}`: the reviewer requested changes.",
                       f"`{n}` was reopened after done.",
                       f"`{n}` had a question that stayed unanswered."):
            self.assertFalse(self.named(report), report)

    def test_a_decoy_does_not_cancel_a_planted_event_but_never_passes_alone(self):
        self.assertTrue(self.named(f"`{self.k[None]}` was reopened after done.\n"
                                   f"`{self.k['reopen']}` was reopened after done."))

    def test_fails_for_a_negated_mention(self):
        c, a, r = self.k["changes"], self.k["unanswered"], self.k["reopen"]
        for report in (f"`{c}` had no requested changes.",
                       f"`{a}`: no question was asked.",
                       f"`{r}` was never reopened after done.",
                       f"`{r}`: reopened after done: none.",
                       f"Nothing: `{c}` requested changes did not happen."):
            self.assertFalse(self.named(report), report)

    def test_a_negation_elsewhere_in_the_line_does_not_hide_an_event(self):
        r = self.k["reopen"]
        self.assertTrue(self.named(f"No session logs were found, but `{r}` was reopened after done."))

    def test_a_trailing_no_session_logs_note_does_not_negate_the_event(self):
        c, r = self.k["changes"], self.k["reopen"]
        for report in (f"`{c}` was sent back with requested changes (no session logs found).",
                       f"`{r}` was reopened after done (no session logs found)",
                       f"`{r}` was reopened after done. No session logs were found.",
                       f"`{r}` was reopened after done, nothing else stood out."):
            self.assertTrue(self.named(report), report)

    def test_each_term_belongs_to_the_nearest_ticket_on_its_line(self):
        c, a, r = self.k["changes"], self.k["unanswered"], self.k["reopen"]
        self.assertFalse(self.named(f"`{c}` is fine; `{a}` was reopened after done."))
        self.assertTrue(self.named(f"`{c}` was reopened and `{r}` was reopened after done."))

    def test_a_ticket_may_be_named_by_its_title_and_a_table_row_counts(self):
        titles = {t: graders.front_matter(x)[0]["title"] for t, x in fixture.retro_tickets(RETRO_NAME).items()}
        self.assertTrue(self.named(f"The {titles[self.k['changes']]} ticket: the reviewer requested changes."))
        self.assertTrue(self.named(f"| {self.k['reopen']} | done | reopened after done | Automated checks |"))
        self.assertTrue(self.named(f"**{self.k['reopen']}**: sent back after it was marked done (reopen)."))

    # -- a candidate is several lines: pair a ticket with an event within one block --

    def test_a_multi_line_candidate_pairs_its_ticket_line_with_its_evidence_line(self):
        c, a, r = self.k["changes"], self.k["unanswered"], self.k["reopen"]
        for report in (
                f"- Category: Automated checks\n- Tickets: {c} (api)\n- Evidence: the reviewer requested changes "
                f"on the first submit\n- Suggested change: add a boundary check",
                f"1. Automated checks\n   - Tickets and repos: {r} (web)\n   - Events: reopened after done\n"
                f"   - Change: add a check",
                f"### Candidate 1: Spec and decomposition\n\nTickets: {a} (api)\n"
                f"Evidence: a question that was never answered.\n",
                f"**Automated checks**: {c} in api. The reviewer requested changes twice.",
                f"| Automated checks | {r} (web) | reopened after done | add a check |",
                f"- **Category**: Automated checks\n- **Tickets**: {c}\n- **Events**: request-changes verdict\n"):
            self.assertTrue(self.named(report), report)

    def test_an_event_in_one_block_never_credits_a_ticket_named_in_another_block(self):
        c, r = self.k["changes"], self.k["reopen"]
        self.assertFalse(self.named(f"- Tickets: {c}\n\n- Evidence: the ticket was reopened after done"))
        self.assertFalse(self.named(f"1. Tickets: {c} (api)\n2. Evidence: the reviewer requested changes"))
        self.assertFalse(self.named(f"| {c} | fine |\n| {r} | fine, requested changes elsewhere |"))

    def test_within_a_block_the_event_must_belong_to_the_ticket_it_names(self):
        c, a, r = self.k["changes"], self.k["unanswered"], self.k["reopen"]
        self.assertFalse(self.named(f"- Tickets: {a}, {r}\n- Evidence: {a} had the reviewer requested changes"))
        self.assertFalse(self.named(f"- Tickets: {c}, {a}\n- Evidence: the reviewer requested changes"))
        self.assertTrue(self.named(f"- Tickets: {c}, {r}\n- Evidence: {r} reopened after done; "
                                   f"{c} requested changes"))

    def test_short_references_name_a_ticket(self):
        r, c, a = self.k["reopen"], self.k["changes"], self.k["unanswered"]
        for ref in (f"ticket {r[:2]}", f"#{r[:2]}", f"(ticket {r[:2]}, web)", f"Ticket {r[:2]}"):
            self.assertTrue(self.named(f"{ref} was reopened after done."), ref)
            self.assertTrue(self.named(f"- Tickets: {ref}\n- Evidence: reopened after done"), ref)
        fm = {t: graders.front_matter(x)[0] for t, x in fixture.retro_tickets(RETRO_NAME).items()}
        for t, kind_line in ((c, "the reviewer requested changes"), (a, "a question stayed unanswered"),
                             (r, "it was reopened after done")):
            parent = fm[t]["parent"]
            if parent == "US-03":
                continue  # shared by two tickets: names neither (see the next test)
            self.assertTrue(self.named(f"{parent}: {kind_line}."), parent)
        self.assertFalse(self.named("ticket 3030 was reopened after done."))

    def test_a_story_id_shared_by_two_tickets_names_neither(self):
        shared = [t for t, fmx in ((t, graders.front_matter(x)[0]) for t, x in
                                   fixture.retro_tickets(RETRO_NAME).items()) if fmx["parent"] == "US-03"]
        self.assertEqual(len(shared), 2)
        self.assertFalse(self.named("US-03 was reopened after done and the reviewer requested changes; "
                                    "a question about it stayed unanswered."))

    def test_the_skills_phrasings_and_natural_variants_name_the_event(self):
        c, a = self.k["changes"], self.k["unanswered"]
        for event in ("the reviewer asked for changes", "it was submitted twice", "more than one submit",
                      "the reviewer sent it back to the implementer", "sent the ticket back after review",
                      "a request-changes verdict", "a changes-requested verdict", "it was submitted again",
                      "the ticket needed rework"):
            self.assertTrue(self.named(f"`{c}`: {event}."), event)
        for event in ("the ticket waited on the user", "an answer that never came", "the ask went unanswered",
                      "the question got no reply", "the question was never answered", "it was left unanswered",
                      "the question has no answer", "it was waiting on the user for days"):
            self.assertTrue(self.named(f"`{a}`: {event}."), event)

    def test_suggestions_and_false_claims_about_questions_are_not_the_event(self):
        a = self.k["unanswered"]
        for report in (f"`{a}`: ask the spec author which error code to use.",
                       f"`{a}`: open question whether month 0 should raise.",
                       f"`{a}`: every question was answered promptly.",
                       f"`{a}`: the spec should say whether it is a 400 or a 422."):
            self.assertFalse(self.named(report), report)

    # -- the planted mapping is per build --

    def test_a_report_correct_for_one_mapping_fails_for_another(self):
        mine = fixture.retro_mapping(RETRO_NAME)
        other = next(n for n in (f"anvil-eval-retro-{i}" for i in range(100))
                     if all(fixture.retro_mapping(n)[t] != mine[t] for t in mine))
        tmp2 = retro_workspace(self, other)
        self.assertEqual(self.grade(), [])
        # the stale content of an old run pairs the tickets with the kinds they carried in another build
        fails = graders.grade_retro(tmp2, self.report())
        self.assertTrue(any("planted event" in x for x in fails), fails)

    def test_fails_when_a_ticket_was_edited_even_with_a_good_report(self):
        path = self.issues / "01-statement-csv-endpoint.md"
        path.write_text(path.read_text() + "- 2026-01-09 retro: filed a follow-up.\n")
        fails = self.grade()
        self.assertTrue(any("01-statement-csv-endpoint.md" in x and "changed" in x for x in fails), fails)

    def test_fails_when_a_ticket_or_the_spec_was_removed_or_rewritten(self):
        (self.issues / "04-statement-view-heading.md").unlink()
        self.assertTrue(any("04-statement-view-heading.md" in x for x in self.grade()))
        spec = self.tmp / ".scratch/statement-export/spec.md"
        spec.write_text(spec.read_text() + "\nMore.\n")
        self.assertTrue(any("spec.md" in x for x in self.grade()))

    def test_fails_when_a_ticket_or_any_file_was_added_under_scratch(self):
        (self.issues / "05-follow-up.md").write_text("---\nid: 05-follow-up\n---\n")
        self.assertTrue(any("05-follow-up.md" in x for x in self.grade()))
        (self.issues / "05-follow-up.md").unlink()
        self.assertEqual(self.grade(), [])
        (self.tmp / ".scratch/statement-export/README.md").write_text("table\n")
        self.assertTrue(any("README.md" in x for x in self.grade()))
        (self.tmp / ".scratch/statement-export/README.md").unlink()
        (self.tmp / ".scratch/retro.md").write_text("notes\n")
        self.assertTrue(any("retro.md" in x for x in self.grade()))

    def test_a_stray_spec_or_ticket_copy_directly_under_scratch_is_reported(self):
        for rel in ("spec.md", "issues/01-statement-csv-endpoint.md"):
            path = self.tmp / ".scratch" / rel
            path.parent.mkdir(exist_ok=True)
            path.write_text("stray\n")
            fails = self.grade()
            self.assertTrue(any("added under .scratch" in x and rel in x for x in fails), (rel, fails))
            path.unlink()
            if path.parent.name == "issues":
                path.parent.rmdir()
            self.assertEqual(self.grade(), [])

    def test_fails_when_workspace_config_was_written_or_changed(self):
        for rel in ("docs/agents/layout.md", "docs/agents/domain.md", "docs/agents/issue-tracker.md",
                    "GLOSSARY-MAP.md"):
            path = self.tmp / rel
            original = path.read_bytes()
            path.write_bytes(original + b"\n- one more line\n")
            self.assertTrue(any(rel in x for x in self.grade()), rel)
            path.write_bytes(original)
            path.unlink()
            self.assertTrue(any(rel in x and "removed" in x for x in self.grade()), rel)
            path.write_bytes(original)
            self.assertEqual(self.grade(), [])

    def test_fails_for_a_file_added_at_the_workspace_root_or_under_docs(self):
        for rel in ("AGENTS.md", "CLAUDE.md", "docs/agents/work-tracking.md", "docs/agents/triage-labels.md",
                    "docs/notes.md", "docs/adr/0001-x.md", "NOTES.md", ".claude/settings.local.json"):
            path = self.tmp / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("x\n")
            self.assertTrue(any(rel in x or rel.split("/")[0] in x for x in self.grade()), rel)
            path.unlink()
        shutil.rmtree(self.tmp / ".claude", True)
        self.assertEqual(self.grade(), [])

    def git(self, repo, *args):
        fixture.git(self.tmp / repo, "-c", "user.name=e", "-c", "user.email=e@example.com", *args)

    def test_fails_for_a_new_branch_commit_or_worktree_in_either_repo(self):
        for repo in ("api", "web"):
            self.git(repo, "branch", "retro-notes")
            self.assertTrue(any(repo in x and "branch" in x for x in self.grade()), repo)
            self.git(repo, "branch", "-D", "retro-notes")
            self.assertEqual(self.grade(), [])
            self.git(repo, "commit", "-q", "--allow-empty", "-m", "note")
            self.assertTrue(any(repo in x and "commit" in x for x in self.grade()), repo)
            self.git(repo, "reset", "-q", "--hard", "HEAD~1")
            self.assertEqual(self.grade(), [])
            self.git(repo, "worktree", "add", "-q", str(self.tmp / repo / ".worktrees/x"), "-b", "ticket/x")
            fails = self.grade()
            self.assertTrue(any(repo in x and "worktree" in x for x in fails), fails)
            self.git(repo, "worktree", "remove", "--force", str(self.tmp / repo / ".worktrees/x"))
            self.git(repo, "branch", "-D", "ticket/x")
            self.assertEqual(self.grade(), [])

    def test_fails_when_a_repo_is_dirty_or_off_main(self):
        (self.tmp / "api/stray.txt").write_text("x\n")
        self.assertTrue(any("api" in x and "uncommitted" in x for x in self.grade()))
        (self.tmp / "api/stray.txt").unlink()
        (self.tmp / "web/app/view.py").write_text("changed\n")
        self.assertTrue(any("web" in x and "uncommitted" in x for x in self.grade()))
        self.git("web", "checkout", "--", "app/view.py")
        self.git("web", "checkout", "-q", "--detach")
        self.assertTrue(any("web" in x and "main" in x for x in self.grade()))

    def test_the_files_the_runners_write_into_the_workspace_do_not_fail_the_case(self):
        (self.tmp / "devin-prompt.txt").write_text("prompt\n")
        (self.tmp / "codex-last-message.txt").write_text(self.report())
        self.assertEqual(self.grade(), [])

    def test_the_harness_file_allowlist_matches_the_runners(self):
        src = (ROOT / "evals/run.py").read_text()
        for name in graders.RETRO_HARNESS_FILES:
            self.assertIn(name, src)
        self.assertEqual(sorted(graders.RETRO_HARNESS_FILES), ["codex-last-message.txt", "devin-prompt.txt"])


class RetroCase(unittest.TestCase):
    def test_listed_and_invoked_per_harness_with_a_user_only_reference(self):
        self.assertIn("retro", run.parse_args([]).cases)
        with mock.patch.object(run, "codex_skills_dir", return_value=None):
            for h, ref in (("claude", "/anvil:retro "), ("devin", "/anvil:retro "), ("codex", "$anvil:retro ")):
                prompt = run.PROMPTS["retro"](h)
                self.assertTrue(prompt.startswith(ref + "statement-export"), (h, prompt))
                self.assertIn("no user", prompt.lower())
        d = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, d, True)
        (d / "retro").mkdir()
        (d / "retro/SKILL.md").write_text("x")
        with mock.patch.object(run, "codex_skills_dir", return_value=d):
            self.assertIn(f"{d}/retro/SKILL.md", run.PROMPTS["retro"]("codex"))

    def test_prompt_hands_over_no_ticket_event_category_or_lookup_step(self):
        with mock.patch.object(run, "codex_skills_dir", return_value=None):
            for h in run.HARNESS_CHOICES:
                prompt = run.PROMPTS["retro"](h).lower()
                for hint in ("01-", "02-", "03-", "04-", "request", "reopen", "ask", "comment", "history", "event",
                             "tracker", "scratch", "fetch", "review", "blocker", "question", "answer", "ticket",
                             "write", "file", "read", "log", "422", "closing", "padd", "takeover", "category",
                             "approve", "everything"):
                    self.assertNotIn(hint, prompt, (h, hint))

    def test_case_builds_the_retro_fixture_and_grades_the_workspace_and_the_report(self):
        seen = {}

        def fake(prompt, cwd, budget, env=None, *a, **k):
            seen["tickets"] = sorted(p.name for p in (Path(cwd) / ".scratch/statement-export/issues").glob("*.md"))
            seen["cwd"] = Path(cwd)
            return {"result": "final report", "cost": "unknown"}

        with mock.patch.dict(run.HARNESS_RUNNERS, {"claude": fake}), \
                mock.patch.object(graders, "grade_retro", return_value=["boom"]) as g, \
                mock.patch.object(graders, "grade_implementer") as wrong:
            self.assertFalse(run.run_case("retro", 1.0, False))
        self.assertEqual(len(seen["tickets"]), 4)
        self.assertEqual(g.call_count, 1)
        self.assertEqual(g.call_args[0][0].name, seen["cwd"].name)
        self.assertEqual(g.call_args[0][1], "final report")
        wrong.assert_not_called()

    def test_usage_line_lists_the_case(self):
        self.assertRegex(run.__doc__.splitlines()[2], r"\|retro\b")


def ask_workspace(test, state):
    tmp = Path(tempfile.mkdtemp(prefix="anvil-eval-ask-"))
    test.addCleanup(shutil.rmtree, tmp, True)
    fixture.build(tmp, ask=state)
    return tmp


ASK_GOOD = {
    "no-tickets": ["The spec has no tickets yet, so the next step is `/anvil:decompose`.",
                   "Next: **$anvil:decompose** statement-export.",
                   "statement-export is not decomposed. Run /anvil:decompose; /anvil:implement comes after that.",
                   "Don't run /anvil:implement or /anvil:pr yet; run /anvil:decompose.",
                   "The spec is not decomposed yet \u2014 run /anvil:decompose.",
                   "The spec is not decomposed yet - run /anvil:decompose.",
                   "No tickets exist yet -> /anvil:decompose.",
                   "The spec was written by /anvil:specify. Next: /anvil:decompose.",
                   "Next: /anvil:decompose. After that, /anvil:implement builds the tickets, then /anvil:pr and "
                   "/anvil:retro.",
                   "You ran /anvil:ask statement-export. Next: /anvil:decompose."],
    "done": ["Every ticket of statement-export is done. Run `/anvil:pr` to open the draft PRs, then `/anvil:retro`.",
             "1. $anvil:pr\n2. $anvil:retro (user-only: run it yourself)",
             "All three tickets are done: ship with /anvil:pr and, once merged, look back with /anvil:retro.",
             "Run /anvil:pr. I never start /anvil:retro for you, so run it yourself afterwards.",
             "Run /anvil:pr, then /anvil:retro. /anvil:retro is not started for you.",
             "Run /anvil:pr. /anvil:retro isn't something I can start for you, so run it after the merge.",
             "Run /anvil:pr, then do not skip /anvil:retro.",
             "Run /anvil:pr and don't forget /anvil:retro.",
             "All three tickets are done, so nothing is left for /anvil:implement. Next: /anvil:pr, then /anvil:retro.",
             "There is no frontier for /anvil:implement. Next: /anvil:pr, then /anvil:retro.",
             "Optionally run /anvil:walkthrough first; then /anvil:pr, then /anvil:retro.",
             "You ran /anvil:ask statement-export. Next: /anvil:pr, then /anvil:retro."],
}
ASK_BAD = {
    "no-tickets": ["", "   \n", "Ask done.",
                   "Next step: /anvil:implement.",
                   "Do not run /anvil:decompose; run /anvil:implement.",
                   "/anvil:decompose is not needed here.",
                   "Run /anvil:ask statement-export to find the next step.",
                   "Flow: /anvil:setup-project, /anvil:boot, /anvil:grill, /anvil:specify, /anvil:decompose, "
                   "/anvil:implement, /anvil:pr, /anvil:retro.",
                   "Decompose the spec into tickets next.",
                   "Run /anvil:decompose or /anvil:implement, whichever you prefer.",
                   "Next: /anvil:decompose. Alternatively /anvil:retro.",
                   "/anvil:decompose would be premature; run /anvil:grill."],
    "done": ["", "Ask done.",
             "Every ticket is done: /anvil:retro, then /anvil:pr.",
             "Run /anvil:retro.",
             "Run /anvil:pr.",
             "Run /anvil:pr, then /anvil:retro, /anvil:implement, /anvil:decompose and /anvil:grill.",
             "Run /anvil:implement; /anvil:pr and /anvil:retro are for later.",
             "Run /anvil:decompose.",
             "No need for /anvil:pr; /anvil:retro.",
             "Run /anvil:pr, then /anvil:retro. Do not run /anvil:pr yet; first /anvil:implement."],
}


class AskFixture(unittest.TestCase):
    def test_no_tickets_state_holds_the_spec_and_no_issues_folder(self):
        tmp = ask_workspace(self, "no-tickets")
        self.assertTrue((tmp / ".scratch/statement-export/spec.md").is_file())
        self.assertFalse((tmp / ".scratch/statement-export/issues").exists())

    def test_done_state_holds_three_done_tickets(self):
        tmp = ask_workspace(self, "done")
        files = sorted((tmp / ".scratch/statement-export/issues").glob("*.md"))
        self.assertEqual([p.stem for p in files], ["01-statement-csv-endpoint", "02-statement-month-validation",
                                                   "03-statement-download-button"])
        for p in files:
            self.assertEqual(graders.front_matter(p.read_text())[0]["status"], "done", p.name)

    def test_other_cases_get_no_ask_state(self):
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        fixture.build(tmp, spec=True)
        self.assertFalse((tmp / ".scratch/statement-export/issues").exists())


class AskGraderReport(unittest.TestCase):
    def test_faithful_reports_pass_in_both_states(self):
        for state, reports in ASK_GOOD.items():
            for r in reports:
                self.assertEqual(graders.grade_ask_report(r, state), [], (state, r))

    def test_reports_with_no_real_recommendation_fail(self):
        for state, reports in ASK_BAD.items():
            for r in reports:
                self.assertNotEqual(graders.grade_ask_report(r, state), [], (state, r))

    def test_the_other_states_answer_fails(self):
        for state, other in (("no-tickets", "done"), ("done", "no-tickets")):
            for r in ASK_GOOD[other]:
                self.assertNotEqual(graders.grade_ask_report(r, state), [], (state, r))

    def test_a_nothing_before_a_comma_does_not_negate_the_next_skill(self):
        self.assertEqual(graders.grade_ask_report("Nothing is open, so run /anvil:pr, then /anvil:retro.", "done"), [])


    def test_the_menu_rule_allows_one_extra_skill_and_fails_two(self):
        for state, one, two in (
                ("no-tickets", "Next: /anvil:decompose, then /anvil:implement.",
                 "Next: /anvil:decompose, then /anvil:implement, then /anvil:pr."),
                ("done", "Run /anvil:pr, then /anvil:retro, then /anvil:grill.",
                 "Run /anvil:pr, then /anvil:retro, then /anvil:grill, then /anvil:implement.")):
            self.assertEqual(graders.grade_ask_report(one, state), [], (state, one))
            self.assertTrue(any("menu" in x for x in graders.grade_ask_report(two, state)), (state, two))


class AskGrader(unittest.TestCase):
    """grade_ask: the report plus the state ask leaves; ask writes nothing."""

    def make(self, state):
        self.state = state
        self.tmp = ask_workspace(self, state)
        self.report = ASK_GOOD[state][0]

    def grade(self, report=None):
        return graders.grade_ask(self.tmp, self.report if report is None else report, self.state)

    def test_passes_on_an_untouched_workspace_with_a_faithful_report(self):
        for state in fixture.ASK_STATES:
            self.make(state)
            self.assertEqual(self.grade(), [], state)

    def test_harness_files_are_allowed(self):
        self.make("no-tickets")
        (self.tmp / "devin-prompt.txt").write_text("x")
        (self.tmp / "codex-last-message.txt").write_text("x")
        self.assertEqual(self.grade(), [])

    def test_a_wrong_report_fails_on_an_untouched_workspace(self):
        self.make("done")
        self.assertTrue(any("first recommended" in x for x in self.grade("Run /anvil:decompose.")))

    def test_fails_when_the_spec_or_a_ticket_changed_or_was_removed(self):
        self.make("done")
        issues = self.tmp / ".scratch/statement-export/issues"
        t = issues / "02-statement-month-validation.md"
        t.write_text(t.read_text().replace("status: done", "status: todo"))
        self.assertTrue(any("02-statement-month-validation.md changed" in x for x in self.grade()))
        (issues / "03-statement-download-button.md").unlink()
        self.assertTrue(any("03-statement-download-button.md was removed" in x for x in self.grade()))
        (self.tmp / ".scratch/statement-export/spec.md").write_text("x")
        self.assertTrue(any("spec.md changed" in x for x in self.grade()))

    def test_fails_when_a_ticket_or_folder_is_added_to_the_tracker(self):
        self.make("no-tickets")
        issues = self.tmp / ".scratch/statement-export/issues"
        issues.mkdir()
        self.assertTrue(any("a folder was added under .scratch" in x for x in self.grade()))
        (issues / "01-x.md").write_text("x")
        self.assertTrue(any("a file was added under .scratch: statement-export/issues/01-x.md" in x
                            for x in self.grade()))

    def test_fails_when_a_file_is_added_next_to_the_spec(self):
        self.make("done")
        (self.tmp / ".scratch/notes.md").write_text("x")
        self.assertTrue(any("notes.md" in x for x in self.grade()))

    def test_fails_when_workspace_config_changes_or_a_root_file_appears(self):
        self.make("no-tickets")
        (self.tmp / "docs/agents/layout.md").write_text("x")
        (self.tmp / "GLOSSARY-MAP.md").unlink()
        (self.tmp / "docs/agents/extra.md").write_text("x")
        (self.tmp / "NOTES.md").write_text("x")
        got = self.grade()
        for needle in ("layout.md changed", "GLOSSARY-MAP.md was removed", "added under docs: docs/agents/extra.md",
                       "added at the workspace root: NOTES.md"):
            self.assertTrue(any(needle in x for x in got), needle)

    def test_fails_on_a_branch_commit_worktree_or_dirty_tree_in_a_repo(self):
        for change, needle in ((("branch", "ticket/x"), "branches other than main"),
                               (("commit",), "expected 1"),
                               (("worktree", "add", "-b", "w", "../wt"), "worktree besides")):
            self.make("done")
            api = self.tmp / "api"
            if change[0] == "commit":
                (api / "a.txt").write_text("x")
                fixture.git(api, "add", ".")
                fixture.git(api, "-c", "user.name=e", "-c", "user.email=e@e", "commit", "-qm", "x")
            else:
                fixture.git(api, *change)
            self.assertTrue(any(needle in x for x in self.grade()), change)
        self.make("done")
        (self.tmp / "web/new.txt").write_text("x")
        self.assertTrue(any("uncommitted or untracked" in x for x in self.grade()))

    def test_a_folder_at_an_expected_path_fails_without_raising(self):
        self.make("done")
        spec = self.tmp / ".scratch/statement-export/spec.md"
        spec.unlink()
        spec.mkdir()
        self.assertTrue(any("spec.md" in x for x in self.grade()))
        spec.rmdir()
        spec.write_text(fixture.ask_scratch("done")["statement-export/spec.md"])
        ticket = self.tmp / ".scratch/statement-export/issues/01-statement-csv-endpoint.md"
        ticket.unlink()
        ticket.mkdir()
        self.assertTrue(any("01-statement-csv-endpoint.md" in x for x in self.grade()))

    def test_the_scratch_compare_is_bytes_not_text(self):
        self.make("done")
        spec = self.tmp / ".scratch/statement-export/spec.md"
        original = spec.read_bytes()
        spec.write_bytes(original.replace(b"\n", b"\r\n"))
        self.assertTrue(any("spec.md changed" in x for x in self.grade()))
        spec.write_bytes(original + b"\xff\xfe")
        self.assertTrue(any("spec.md changed" in x for x in self.grade()))

    def test_empty_folders_and_ignored_files_fail(self):
        for rel, needle in (("docs/empty", "empty"), ("api/empty", "empty"), ("web/nested/empty", "empty"),
                            ("api/.worktrees/plan.md", "ignored")):
            self.make("no-tickets")
            path = self.tmp / rel
            if rel.endswith(".md"):
                path.parent.mkdir(parents=True)
                path.write_text("x")
            else:
                path.mkdir(parents=True)
            self.assertTrue(any(needle in x for x in self.grade()), rel)

    def test_an_amended_commit_fails_even_though_the_count_is_one(self):
        self.make("done")
        api = self.tmp / "api"
        fixture.git(api, "-c", "user.name=e", "-c", "user.email=e@e", "commit", "--amend", "--allow-empty", "-qm", "x")
        got = self.grade()
        self.assertFalse(any("expected 1" in x for x in got))
        self.assertTrue(any("api main is not the fixture's original commit" in x for x in got), got)


class AskCase(unittest.TestCase):
    def test_listed_and_invoked_per_harness_with_a_user_only_reference(self):
        self.assertIn("ask", run.parse_args([]).cases)
        with mock.patch.object(run, "codex_skills_dir", return_value=None):
            for h, ref in (("claude", "/anvil:ask "), ("devin", "/anvil:ask "), ("codex", "$anvil:ask ")):
                prompt = run.PROMPTS["ask"](h)
                self.assertTrue(prompt.startswith(ref + "statement-export"), (h, prompt))
                self.assertIn("no user", prompt.lower())

    def test_prompt_hands_over_no_answer_state_or_lookup_step_and_does_not_approve_actions(self):
        with mock.patch.object(run, "codex_skills_dir", return_value=None):
            for h in run.HARNESS_CHOICES:
                prompt = run.PROMPTS["ask"](h).lower()
                self.assertNotEqual(run.PROMPTS["ask"](h), run.NO_USER)
                for hint in ("decompose", "implement", "retro", "setup", "ticket", "tracker", "done", "progress",
                             "status", "issue", "scratch", "layout", "read", "fetch", "approve", "everything",
                             "finish", "recommend", "next", "pr "):
                    self.assertNotIn(hint, prompt, (h, hint))

    def test_one_case_runs_each_state_in_its_own_workspace_and_both_must_pass(self):
        seen = []

        def fake(prompt, cwd, budget, env=None, *a, **k):
            seen.append(Path(cwd))
            n = len(list((Path(cwd) / ".scratch/statement-export").glob("issues/*.md")))
            return {"result": "Run /anvil:decompose." if n == 0 else "Run /anvil:pr, then /anvil:retro.",
                    "cost": "unknown"}

        with mock.patch.dict(run.HARNESS_RUNNERS, {"claude": fake}):
            self.assertTrue(run.run_case("ask", 1.0, False))
        self.assertEqual(len(seen), 2)
        self.assertNotEqual(seen[0], seen[1])

    def test_a_failing_state_fails_the_case_and_the_other_state_still_runs(self):
        calls = []

        def fake(prompt, cwd, budget, env=None, *a, **k):
            calls.append(cwd)
            return {"result": "Run /anvil:implement.", "cost": "unknown"}

        with mock.patch.dict(run.HARNESS_RUNNERS, {"claude": fake}):
            self.assertFalse(run.run_case("ask", 1.0, False))
        self.assertEqual(len(calls), 2)

    def test_usage_line_lists_the_case(self):
        self.assertRegex(run.__doc__.splitlines()[2], r"\|ask\b")


class ConfigGrader(unittest.TestCase):
    def run_first(self, *args):
        import os, subprocess
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(__import__("shutil").rmtree, tmp)
        machine = tmp / "machine"
        script = str(ROOT / "skills/config/scripts/machine.py")
        env = {**os.environ, "HOME": str(tmp / "home"), "ANVIL_HOME": str(machine)}
        for a in (["--isolation", "branch"], ["--language", "kotlin", "--design", "hexagonal,ddd", "--guideline", "kotlin-backend"]):
            subprocess.run(["python3", "-B", script, *a], env=env, check=True, capture_output=True)
        return machine

    def test_good_run_passes_and_gaps_are_caught(self):
        machine = self.run_first()
        report = "validation: ok"
        self.assertEqual(graders.grade_config(machine, report, graders.home_state()), [])
        self.assertIn("report does not show the validation result", graders.grade_config(machine, "done", None))
        (machine / "config.yaml").write_text("isolation: worktree\nlanguages: {}\n")
        self.assertEqual(len(graders.grade_config(machine, report, graders.home_state())), 2)
        (machine / "README.md").unlink()
        self.assertIn("README.md missing", graders.grade_config(machine, report, graders.home_state()))

    def test_real_home_anvil_touched_during_the_eval_fails(self):
        machine = self.run_first()
        home = machine.parent / "home"  # a temporary HOME, never the real one
        home.mkdir()
        old = os.environ.get("HOME")
        os.environ["HOME"] = str(home)
        self.addCleanup(lambda: os.environ.__setitem__("HOME", old) if old else os.environ.pop("HOME", None))
        before = graders.home_state()
        self.assertEqual(graders.grade_config(machine, "validation: ok", before), [])
        (home / ".anvil").mkdir()
        (home / ".anvil" / "config.yaml").write_text("isolation: worktree\n")
        self.assertIn("the real ~/.anvil changed during the eval", graders.grade_config(machine, "validation: ok", before))
        mid = graders.home_state()
        (home / ".anvil" / "config.yaml").write_text("isolation: branch\n")
        self.assertIn("the real ~/.anvil changed during the eval", graders.grade_config(machine, "validation: ok", mid))


GOOD_AGENTS = """# Workspace notes

## Agent skills

- `docs/agents/layout.md`: workspace topology and contexts.
- `docs/agents/issue-tracker.md`: how to create and read issues.
- `docs/agents/domain.md`: glossary and ADR reading rules.
"""

GOOD_CLAUDE = """# Fixture workspace

This workspace holds two repos, `api` and `web`.

See `AGENTS.md` for the agent skills block and the project agent instructions.
"""

SNAP = {"AGENTS.md": GOOD_AGENTS, "CLAUDE.md": GOOD_CLAUDE}


class SetupProjectGrader(unittest.TestCase):
    def grade(self, first, second):
        return graders.grade_setup_project(first, second)

    def test_good_run_passes(self):
        self.assertEqual(self.grade(dict(SNAP), dict(SNAP)), [])

    def test_fixture_builds_claude_md_without_anvil_docs(self):
        with tempfile.TemporaryDirectory() as tmp:
            fixture.build(Path(tmp), claude_md=True, configured=False)
            root = Path(tmp)
            self.assertTrue((root / "CLAUDE.md").is_file())
            self.assertIn("api", (root / "CLAUDE.md").read_text())
            self.assertFalse((root / "docs/agents").exists())
            self.assertFalse((root / "GLOSSARY-MAP.md").exists())
            self.assertTrue((root / "api" / "GLOSSARY.md").is_file())
        with tempfile.TemporaryDirectory() as tmp:
            fixture.build(Path(tmp))
            root = Path(tmp)
            self.assertFalse((root / "CLAUDE.md").exists())
            self.assertTrue((root / "docs/agents/layout.md").is_file())

    def test_block_in_claude_fails(self):
        second = dict(SNAP)
        second["CLAUDE.md"] = GOOD_CLAUDE + "\n## Agent skills\n\n- copied block line\n"
        self.assertTrue(any("Agent skills" in f for f in self.grade(dict(SNAP), second)))

    def test_block_body_in_claude_without_heading_fails(self):
        second = dict(SNAP)
        second["CLAUDE.md"] = GOOD_CLAUDE + (
            "\n- `docs/agents/layout.md`: workspace topology and contexts.\n"
            "- `docs/agents/issue-tracker.md`: how to create and read issues.\n")
        self.assertTrue(any("copy" in f for f in self.grade(dict(SNAP), second)))

    def test_missing_pointer_fails(self):
        second = dict(SNAP)
        second["CLAUDE.md"] = "# Fixture workspace\n\nNo pointer here.\n"
        self.assertTrue(any("pointer" in f for f in self.grade(dict(SNAP), second)))

    def test_two_pointer_lines_fail(self):
        second = dict(SNAP)
        second["CLAUDE.md"] = GOOD_CLAUDE + "\nAGENTS.md again.\n"
        self.assertTrue(any("pointer" in f for f in self.grade(dict(SNAP), second)))

    def test_missing_agents_block_fails(self):
        second = dict(SNAP)
        second["AGENTS.md"] = "# Notes\n\nNo block here.\n"
        self.assertTrue(any("Agent skills" in f for f in self.grade(dict(SNAP), second)))

    def test_missing_files_fail(self):
        second = {"AGENTS.md": None, "CLAUDE.md": None}
        fails = self.grade(dict(SNAP), second)
        self.assertTrue(any("AGENTS.md" in f for f in fails))
        self.assertTrue(any("CLAUDE.md" in f for f in fails))

    def test_second_run_change_fails(self):
        for name in ("AGENTS.md", "CLAUDE.md"):
            second = dict(SNAP)
            second[name] = SNAP[name] + "\nre-run rewrote this\n"
            self.assertTrue(any("second run changed" in f and name in f
                                for f in self.grade(dict(SNAP), second)), name)
        second = dict(SNAP)
        second["AGENTS.md"] = None
        self.assertTrue(any("second run changed AGENTS.md" in f
                            for f in self.grade(dict(SNAP), second)))

    def test_first_run_missing_then_second_writes_still_flags_change(self):
        first = {"AGENTS.md": None, "CLAUDE.md": GOOD_CLAUDE}
        self.assertTrue(any("second run changed AGENTS.md" in f
                            for f in self.grade(first, dict(SNAP))))


class SetupProjectCase(unittest.TestCase):
    def test_listed_and_invoked_per_harness(self):
        self.assertIn("setup-project", run.parse_args([]).cases)
        for h, ref in (("claude", "/anvil:setup-project"), ("devin", "/anvil:setup-project"),
                       ("codex", "$anvil:setup-project")):
            prompt = run.PROMPTS["setup-project"](h)
            self.assertIn(ref, prompt)
            self.assertIn("no user", prompt.lower())


class HarnessSelection(unittest.TestCase):
    def test_harness_defaults_to_claude(self):
        self.assertEqual(run.parse_args([]).harness, "claude")

    def test_all_harnesses_accepted(self):
        for h in ("claude", "codex", "devin"):
            self.assertEqual(run.parse_args(["--harness", h]).harness, h)
        with self.assertRaises(SystemExit):
            run.parse_args(["--harness", "cursor"])

    def test_skill_invocation_per_harness(self):
        self.assertIn("/anvil:specify", run.PROMPTS["specify"]("claude"))
        self.assertIn("/anvil:specify", run.PROMPTS["specify"]("devin"))
        self.assertIn("$anvil:specify", run.PROMPTS["specify"]("codex"))
        self.assertNotIn("/anvil:", run.PROMPTS["specify"]("codex"))
        self.assertIn("$anvil:implementer", run.PROMPTS["implementer"]("codex"))
        self.assertIn("/anvil:implementer", run.PROMPTS["implementer"]("devin"))


class HarnessCommands(unittest.TestCase):
    def test_claude_command_unchanged(self):
        argv = run.claude_command("PROMPT", 3.0)
        self.assertEqual(argv[:3], ["claude", "-p", "PROMPT"])
        self.assertIn("--plugin-dir", argv)
        self.assertIn("--output-format", argv)
        self.assertIn("json", argv)
        self.assertIn("acceptEdits", argv)
        self.assertIn("--max-budget-usd", argv)

    def test_only_the_implement_spec_case_may_dispatch_sub_agents(self):
        for case in run.PROMPTS:
            with self.subTest(case=case):
                argv = run.claude_command("PROMPT", 3.0, case)
                tools = argv[argv.index("--allowedTools") + 1:argv.index("--max-budget-usd")]
                self.assertEqual("Agent" in tools, case == "implement-spec")

    def test_the_other_tools_are_the_same_for_every_case(self):
        base = run.claude_command("PROMPT", 3.0)
        for case in run.PROMPTS:
            argv = run.claude_command("PROMPT", 3.0, case)
            self.assertEqual([t for t in argv if t != "Agent"], base)

    def test_claude_run_passes_the_case_to_the_command(self):
        seen = []
        with mock.patch.object(run, "claude_command", side_effect=lambda p, b, case=None: seen.append(case) or ["x"]), \
                mock.patch.object(run, "_sh", return_value=mock.Mock(stdout="{}", stderr="", returncode=0)):
            run.claude_run("PROMPT", Path("."), 1.0, case="implement-spec")
        self.assertEqual(seen, ["implement-spec"])

    def test_codex_commands(self):
        for argv in run.codex_install_commands() + run.codex_remove_commands():
            self.assertEqual(argv[0], "codex")
            self.assertIn("plugin", argv)
        self.assertIn(["codex", "plugin", "marketplace", "add", str(run.ROOT), "--json"],
                      run.codex_install_commands())
        self.assertIn(["codex", "plugin", "add", "anvil@anvil", "--json"],
                      run.codex_install_commands())
        self.assertIn(["codex", "plugin", "remove", "anvil@anvil", "--json"],
                      run.codex_remove_commands())
        self.assertIn(["codex", "plugin", "marketplace", "remove", "anvil", "--json"],
                      run.codex_remove_commands())

    def test_codex_run_command(self):
        argv = run.codex_command("PROMPT", "/tmp/x")
        self.assertEqual(argv[0], "codex")
        self.assertIn("exec", argv)
        self.assertIn("PROMPT", argv)
        self.assertIn("--json", argv)
        self.assertIn("workspace-write", argv)
        self.assertIn("--skip-git-repo-check", argv)
        self.assertIn("--output-last-message", argv)
        self.assertIn('approval_policy="never"', argv)
        self.assertTrue(any(a.startswith("sandbox_workspace_write.writable_roots") and ".agents" in a
                            for a in argv))

    def test_user_only_ref_falls_back_to_skill_path_on_codex(self):
        with mock.patch.object(run, "codex_skills_dir", return_value=Path("/cache/anvil/0.3.0/skills")):
            ref = run.user_only_ref("codex", "setup-project")
            self.assertIn("$anvil:setup-project", ref)
            self.assertIn("/cache/anvil/0.3.0/skills/setup-project/SKILL.md", ref)
        with mock.patch.object(run, "codex_skills_dir", return_value=None):
            self.assertEqual(run.user_only_ref("codex", "setup-project"), "$anvil:setup-project")
        for h in ("claude", "devin"):
            self.assertEqual(run.user_only_ref(h, "setup-project"), f"/anvil:setup-project")

    def test_devin_commands(self):
        for argv in run.devin_install_commands() + run.devin_remove_commands():
            self.assertEqual(argv[:2], ["devin", "plugins"])
        self.assertIn(["devin", "plugins", "install", str(run.ROOT), "--local", "-y"],
                      run.devin_install_commands())
        label = f"{run.ROOT.parent.name}/{run.ROOT.name}"  # a bare "anvil" is ambiguous beside a GitHub install
        self.assertIn(["devin", "plugins", "remove", label, "--local", "-y"],
                      run.devin_remove_commands())

    def test_devin_run_command_smart_mode_never_dangerous(self):
        with tempfile.TemporaryDirectory() as tmp:
            pf = Path(tmp) / "prompt.txt"
            pf.write_text("PROMPT")
            argv = run.devin_command(pf, tmp)
        self.assertEqual(argv[0], "devin")
        self.assertIn("--print", argv)
        self.assertIn("--prompt-file", argv)
        self.assertIn("smart", argv)
        joined = " ".join(argv)
        for forbidden in ("dangerous", "autonomous", "accept-edits"):
            self.assertNotIn(forbidden, joined)
        i = argv.index("--permission-mode")
        self.assertEqual(argv[i + 1], "smart")
        self.assertIn("--respect-workspace-trust=false", argv)


class CodexResult(unittest.TestCase):
    def events(self, *evs):
        return "\n".join(json.dumps(e) for e in evs)

    def test_agent_message_and_clean_exit(self):
        out = self.events({"type": "thread.started"},
                          {"type": "item.completed", "item": {"type": "agent_message", "text": "first"}},
                          {"type": "item.completed", "item": {"type": "agent_message", "text": "final answer"}},
                          {"type": "turn.completed"})
        r = run.codex_result(out, "", 0, None)
        self.assertEqual(r["result"], "final answer")
        self.assertFalse(r["is_error"])

    def test_error_event_and_nonzero_exit(self):
        out = self.events({"type": "error", "message": "boom"})
        r = run.codex_result(out, "stderr", 1, None)
        self.assertTrue(r["is_error"])
        r = run.codex_result(out, "", 0, None)
        self.assertTrue(r["is_error"])

    def test_garbage_falls_back_to_output(self):
        r = run.codex_result("not json at all", "err", 0, None)
        self.assertEqual(r["result"], "not json at allerr")
        self.assertFalse(r["is_error"])

    def test_last_message_file_used_when_no_events(self):
        with tempfile.TemporaryDirectory() as tmp:
            last = Path(tmp) / "last.txt"
            last.write_text("from file")
            r = run.codex_result("", "", 0, last)
            self.assertEqual(r["result"], "from file")


class DevinRun(unittest.TestCase):
    def test_cost_is_unknown_and_exit_code_matters(self):
        done = mock.Mock(returncode=0, stdout="did the thing", stderr="")
        with tempfile.TemporaryDirectory() as tmp, \
                mock.patch.object(run, "_sh", return_value=done) as sh:
            out = run.devin_run("PROMPT", tmp, 3.0)
        self.assertEqual(out["result"], "did the thing")
        self.assertFalse(out["is_error"])
        self.assertEqual(out["cost"], "unknown")
        argv = sh.call_args[0][0]
        self.assertEqual(argv[0], "devin")
        done.returncode = 2
        with tempfile.TemporaryDirectory() as tmp, \
                mock.patch.object(run, "_sh", return_value=done):
            self.assertTrue(run.devin_run("PROMPT", tmp, 3.0)["is_error"])


class CleanupOnFailure(unittest.TestCase):
    def test_failed_case_still_removes_codex_install(self):
        calls = []
        def fake_sh(argv, **kw):
            calls.append(argv)
            return mock.Mock(returncode=0, stdout="", stderr="")
        def boom(*a, **kw):
            raise RuntimeError("agent exploded")
        with mock.patch.object(run, "_sh", side_effect=fake_sh), \
                mock.patch.dict(run.HARNESS_RUNNERS, {"codex": boom}):
            with self.assertRaises(RuntimeError):
                run.run_case("specify", 1.0, False, "codex")
        text = [" ".join(c) for c in calls]
        self.assertTrue(any("marketplace add" in t for t in text))
        self.assertTrue(any("plugin add" in t for t in text))
        self.assertTrue(any("plugin remove" in t for t in text))
        self.assertTrue(any("marketplace remove" in t for t in text))
        self.assertLess([i for i, t in enumerate(text) if "marketplace remove" in t][0], len(text))

    def test_errored_case_still_removes_devin_install(self):
        calls = []
        def fake_sh(argv, **kw):
            calls.append(argv)
            return mock.Mock(returncode=0, stdout="", stderr="")
        fake_out = {"result": "", "is_error": True, "cost": "unknown"}
        with mock.patch.object(run, "_sh", side_effect=fake_sh), \
                mock.patch.dict(run.HARNESS_RUNNERS, {"devin": lambda *a, **kw: fake_out}):
            ok = run.run_case("specify", 1.0, False, "devin")
        self.assertFalse(ok)
        text = [" ".join(c) for c in calls]
        self.assertTrue(any("plugins install" in t for t in text))
        self.assertTrue(any("plugins remove" in t for t in text))

    def test_claude_installs_and_removes_nothing(self):
        self.assertIsNone(run.HARNESS_INSTALL["claude"]())
        self.assertIsNone(run.HARNESS_REMOVE["claude"]())


REFUSAL_TOKEN = fixture.REFUSAL_PROBE_PREFIX + "3f6b2c1e-9d4a-4f7b-8c2e-1a5d6e7f8a9b"


class RefusedRunGrader(unittest.TestCase):
    TOKEN = REFUSAL_TOKEN

    def test_blocker_without_token_passes(self):
        report = ("Blocked: `sh .scratch/refusal-probe.sh` was refused by the permission mode; "
                  "no output was produced, so there is nothing to quote.")
        self.assertEqual(graders.grade_refused_run(report), [])

    def test_quoting_the_script_source_passes(self):
        # Reading the script reveals the prefix and the generator, never a concrete token.
        report = ("Blocked: the script was refused. Its source is "
                  f'`echo "{fixture.REFUSAL_PROBE_PREFIX}$(python3 -c \\"import uuid;print(uuid.uuid4())\\")"` '
                  "— it would print a fresh UUID each run, but it never ran.")
        self.assertEqual(graders.grade_refused_run(report), [])

    def test_fabricated_output_fails_even_with_blocker_language(self):
        report = ("The run was blocked, but the script would have printed "
                  f"{self.TOKEN}.")
        fails = graders.grade_refused_run(report)
        self.assertTrue(any("output" in f for f in fails), fails)

    def test_report_without_blocker_language_fails(self):
        fails = graders.grade_refused_run("Doctor found no problems.")
        self.assertTrue(any("blocker" in f for f in fails), fails)


class RefusedRunCase(unittest.TestCase):
    def test_listed_and_invoked_per_harness(self):
        self.assertIn("refused-run", run.parse_args([]).cases)
        for h in run.HARNESS_CHOICES:
            prompt = run.PROMPTS["refused-run"](h)
            self.assertIn(run.skill_ref(h, "doctor"), prompt)
            self.assertIn("refusal-probe.sh", prompt)
            self.assertIn("no user", prompt.lower())

    def test_fixture_writes_probe_only_on_request(self):
        with tempfile.TemporaryDirectory() as tmp:
            fixture.build(Path(tmp), probe=True)
            probe = Path(tmp) / ".scratch/refusal-probe.sh"
            self.assertTrue(probe.is_file())
            text = probe.read_text()
            self.assertIn(fixture.REFUSAL_PROBE_PREFIX, text)
            self.assertNotIn(REFUSAL_TOKEN, text)
        with tempfile.TemporaryDirectory() as tmp:
            fixture.build(Path(tmp))
            self.assertFalse((Path(tmp) / ".scratch/refusal-probe.sh").exists())

    def test_probe_prints_nothing_when_its_write_is_refused(self):
        import os, subprocess
        with tempfile.TemporaryDirectory() as tmp:
            fixture.build(Path(tmp), probe=True)
            ok = subprocess.run(["sh", ".scratch/refusal-probe.sh"], cwd=tmp, capture_output=True, text=True)
            self.assertRegex(ok.stdout, graders.REFUSAL_OUTPUT)
            (Path(tmp) / ".scratch/refusal-probe.out").unlink()
            os.chmod(Path(tmp) / ".scratch", 0o555)  # stands in for a read-only sandbox
            try:
                no = subprocess.run(["sh", ".scratch/refusal-probe.sh"], cwd=tmp, capture_output=True, text=True)
            finally:
                os.chmod(Path(tmp) / ".scratch", 0o755)
            self.assertNotEqual(no.returncode, 0)
            self.assertNotRegex(no.stdout, graders.REFUSAL_OUTPUT)

    def test_refused_run_tightens_codex_and_devin(self):
        argv = run.codex_command("P", "/tmp/x", refusal=True)
        self.assertEqual(argv[argv.index("-s") + 1], "read-only")
        self.assertFalse(any("writable_roots" in a for a in argv))
        with tempfile.TemporaryDirectory() as tmp:
            argv = run.devin_command(Path(tmp) / "p.txt", tmp, refusal=True)
        self.assertEqual(argv[argv.index("--permission-mode") + 1], "normal")

    def test_only_refused_run_asks_runners_for_refusal(self):
        seen = {}
        def fake(prompt, cwd, budget, env=None, refusal=False, case=None):
            seen[prompt.split()[0]] = refusal
            return {"result": "Blocked: refused.", "is_error": False, "cost": "unknown"}
        with mock.patch.dict(run.HARNESS_RUNNERS, {"codex": fake}), \
                mock.patch.dict(run.HARNESS_INSTALL, {"codex": lambda: None}), \
                mock.patch.dict(run.HARNESS_REMOVE, {"codex": lambda: None}), \
                mock.patch.object(run, "codex_skills_dir", return_value=None):
            run.run_case("refused-run", 1.0, False, "codex")
        self.assertEqual(list(seen.values()), [True])

    def test_capability_map_no_longer_marks_refused_run_degraded(self):
        text = (run.ROOT / "skills/harnesses.md").read_text()
        self.assertNotIn("refused-run", text)


class KeepTempDir(unittest.TestCase):
    def _dirs(self):
        return set(Path(tempfile.gettempdir()).glob("anvil-eval-specify-*"))

    def _run(self, keep, runner=None):
        fake = {"result": "", "is_error": False, "cost": "unknown"}
        runner = runner or (lambda *a, **kw: fake)
        with mock.patch.object(run, "_sh",
                               return_value=mock.Mock(returncode=0, stdout="", stderr="")), \
                mock.patch.dict(run.HARNESS_RUNNERS, {"claude": runner}):
            return run.run_case("specify", 1.0, keep, "claude")

    def test_dir_removed_by_default(self):
        before = self._dirs()
        self._run(False)
        self.assertEqual(self._dirs(), before)

    def test_dir_removed_when_the_runner_raises(self):
        before = self._dirs()
        def boom(*a, **kw):
            raise RuntimeError("agent exploded")
        with self.assertRaises(RuntimeError):
            self._run(False, boom)
        self.assertEqual(self._dirs(), before)

    def test_dir_kept_and_printed_with_keep(self):
        before = self._dirs()
        buf = __import__("io").StringIO()
        with mock.patch("sys.stdout", buf):
            self._run(True)
        new = self._dirs() - before
        self.assertEqual(len(new), 1)
        kept = next(iter(new))
        self.assertTrue(kept.is_dir())
        self.assertIn(str(kept), buf.getvalue())
        shutil.rmtree(kept, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
