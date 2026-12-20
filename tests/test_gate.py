"""The gate script runs a repo's verify command itself and records one JSON result.

Every test builds a throwaway repo in a temp folder; nothing here touches the real repo.
"""
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

GATE = Path(__file__).resolve().parent.parent / "skills" / "implement" / "scripts" / "gate.py"


def fixture(verify, cap=None, limit=None):
    tmp = tempfile.TemporaryDirectory()
    repo = Path(tmp.name)
    (repo / "docs" / "agents").mkdir(parents=True)
    extra = f"max_attempts: {cap}\n" if cap else ""
    extra += f"verify_timeout_minutes: {limit}\n" if limit else ""
    (repo / "docs" / "agents" / "layout.md").write_text(f"---\ntopology: single\nisolation: worktree\nverify: {verify}\n{extra}---\nOne repo.\n")
    subprocess.run("git init -q -b main && git add -A && git -c user.name=t -c user.email=t@t commit -qm init", shell=True, cwd=repo, check=True)
    return tmp, repo


def edit(repo, text="x"):
    """A fix round: change tracked work, so the gate sees different work."""
    (repo / "docs" / "agents" / "domain.md").write_text(text)
    subprocess.run("git add -A", shell=True, cwd=repo, check=True)


def gate(repo, ticket="T-1", base="main"):
    run = subprocess.run([sys.executable, str(GATE), "--repo", str(repo), "--ticket", ticket, "--base", base], capture_output=True, text=True)
    result = repo / ".scratch" / "gate" / f"{ticket}.json"
    return run, json.loads(result.read_text()) if result.exists() else None


class Settings(unittest.TestCase):
    """max_attempts and verify_timeout_minutes are defined once, in the gate; setup-project's loop_settings reuses them."""

    def setUp(self):
        sys.path.insert(0, str(GATE.parent))
        self.addCleanup(sys.path.remove, str(GATE.parent))
        import gate
        self.gate = gate

    def test_attempts_are_an_integer_of_one_or_more(self):
        self.assertEqual([self.gate.parse_attempts(v) for v in ("2", "0", "x", "1.5", "-1")], [2, None, None, None, None])

    def test_minutes_are_a_positive_finite_number(self):
        self.assertEqual([self.gate.parse_minutes(v) for v in ("1.5", "0", "-1", "x", "inf", "nan")], [1.5, None, None, None, None, None])

    def test_loop_settings_has_no_validation_of_its_own(self):
        sys.path.insert(0, str(GATE.parents[2] / "setup-project" / "scripts"))
        self.addCleanup(sys.path.remove, str(GATE.parents[2] / "setup-project" / "scripts"))
        import loop_settings
        self.assertFalse(hasattr(loop_settings, "minutes"))
        self.assertEqual(loop_settings.defaults("claude")["max_attempts"], self.gate.DEFAULT_ATTEMPTS)


class Gate(unittest.TestCase):
    def test_failing_verify_is_a_failed_verdict_with_its_exit_code_and_a_log(self):
        tmp, repo = fixture("sh -c 'echo boom; exit 1'")
        with tmp:
            run, res = gate(repo)
            self.assertNotEqual(run.returncode, 0)
            self.assertEqual((res["verdict"], res["exit_code"]), ("failed", 1))
            self.assertIn("boom", Path(res["log"]).read_text())

    def test_verify_that_cannot_start_is_a_failed_verdict_with_a_reason(self):
        tmp, repo = fixture("no-such-program-anvil --x")
        with tmp:
            run, res = gate(repo)
            self.assertNotEqual(run.returncode, 0)
            self.assertEqual(res["verdict"], "failed")
            self.assertTrue(res["reason"])

    def test_passing_verify_is_a_passed_verdict_the_caller_can_read(self):
        tmp, repo = fixture("true")
        with tmp:
            run, res = gate(repo)
            self.assertEqual(run.returncode, 0)
            self.assertEqual((res["verdict"], res["exit_code"]), ("passed", 0))
            self.assertEqual(json.loads(run.stdout), res)

    def test_running_twice_on_unchanged_work_gives_the_same_verdict(self):
        for verify in ("true", "false"):
            tmp, repo = fixture(verify)
            with tmp:
                _, first = gate(repo)
                _, second = gate(repo)
                self.assertIsNotNone(first)
                self.assertEqual(first, second)


RAND = "python3 -c \"import random; print('FAIL: t%f' % random.random()); raise SystemExit(1)\""
RAND_QUIET = "python3 -c \"import random; print('boom %f' % random.random()); raise SystemExit(1)\""
FAILS = "sh -c 'echo \"FAIL: test_a\"; exit 1'"


SPAWN = "python3 -c \"import subprocess,time; open('pid','w').write(str(subprocess.Popen(['sleep','60']).pid)); time.sleep(60)\""


class Fingerprint(unittest.TestCase):
    def test_result_carries_a_fingerprint_that_follows_the_work(self):
        tmp, repo = fixture("true")
        with tmp:
            _, first = gate(repo)
            _, same = gate(repo)
            edit(repo)
            _, changed = gate(repo)
            self.assertRegex(first["fingerprint"], r"^[0-9a-f]{64}$")
            self.assertEqual(first["fingerprint"], same["fingerprint"])
            self.assertNotEqual(first["fingerprint"], changed["fingerprint"])


class Timeout(unittest.TestCase):
    def test_verify_past_the_limit_is_killed_and_blocked_with_a_timeout_reason_and_no_child_left(self):
        tmp, repo = fixture(SPAWN, limit="0.03")
        with tmp:
            run, res = gate(repo)
            self.assertEqual(res["verdict"], "blocked")
            self.assertIn("timed out", res["reason"])
            self.assertIsNone(res["escalation"])
            pid = int((repo / "pid").read_text())
            for _ in range(50):
                try:
                    os.kill(pid, 0)
                except ProcessLookupError:
                    break
                time.sleep(0.1)
            else:
                self.fail("the verify command's child is still running")

    def test_default_limit_is_thirty_minutes_and_an_invalid_one_falls_back(self):
        for limit in (None, "abc", "0", "-5"):
            with self.subTest(limit=limit):
                tmp, repo = fixture("true", limit=limit)
                with tmp:
                    run, res = gate(repo)
                    self.assertEqual((res["verdict"], res["verify_timeout_minutes"]), ("passed", 30))

    def test_a_timeout_is_not_an_attempt_and_leaves_the_state_alone(self):
        tmp, repo = fixture("sleep 60", limit="0.02")
        with tmp:
            state = repo / ".scratch" / "gate" / "T-1.state.json"
            self.assertEqual(gate(repo)[1]["attempts"], 0)
            self.assertFalse(state.exists())
            edit(repo, "a")
            res = gate(repo)[1]
            self.assertEqual((res["verdict"], res["attempts"], res["escalation"]), ("blocked", 0, None))
            self.assertFalse(state.exists())

    def test_tamper_wins_over_a_timeout(self):
        tmp, repo = fixture("sleep 60", limit="0.02")
        with tmp:
            path = repo / "docs" / "agents" / "layout.md"
            path.write_text(path.read_text().replace("sleep 60", "sleep 61"))
            res = gate(repo)[1]
            self.assertEqual((res["verdict"], res["escalation"]["event"]), ("blocked", "tamper"))

    def test_limit_in_layout_is_reported(self):
        tmp, repo = fixture("true", limit="2.5")
        with tmp:
            self.assertEqual(gate(repo)[1]["verify_timeout_minutes"], 2.5)


class Attempts(unittest.TestCase):
    def rounds(self, repo, n):
        res = []
        for i in range(n):
            if i:
                edit(repo, f"fix {i}")
            res.append(gate(repo)[1])
        return res

    def test_default_cap_of_three_blocks_after_the_third_fix_round_with_an_escalation(self):
        tmp, repo = fixture(RAND)
        with tmp:
            res = self.rounds(repo, 4)  # the build, then three fix rounds
            self.assertEqual([r["verdict"] for r in res], ["failed"] * 3 + ["blocked"])
            self.assertEqual(res[3]["attempts"], 3)
            self.assertEqual(res[3]["escalation"]["event"], "attempt_cap")

    def test_cap_in_layout_blocks_after_that_many_fix_rounds(self):
        tmp, repo = fixture(RAND, cap=1)
        with tmp:
            res = self.rounds(repo, 2)
            self.assertEqual([r["verdict"] for r in res], ["failed", "blocked"])
            self.assertEqual(res[1]["attempts"], 1)

    def test_same_failing_checks_two_fix_rounds_in_a_row_block_early_with_both_failure_sets(self):
        tmp, repo = fixture(FAILS)
        with tmp:
            res = self.rounds(repo, 3)
            self.assertEqual([r["verdict"] for r in res], ["failed", "failed", "blocked"])
            self.assertEqual(res[2]["escalation"]["event"], "no_progress")
            self.assertEqual(res[2]["round_failures"], [["FAIL: test_a"], ["FAIL: test_a"]])

    def test_failures_without_a_check_line_are_told_apart_by_the_log_tail(self):
        tmp, repo = fixture(RAND_QUIET)
        with tmp:
            res = self.rounds(repo, 3)
            self.assertEqual([r["verdict"] for r in res], ["failed"] * 3)

    def test_invalid_cap_falls_back_to_three(self):
        for cap in ("abc", "0"):
            tmp, repo = fixture(RAND, cap=cap)
            with tmp:
                res = self.rounds(repo, 4)
                self.assertEqual([r["verdict"] for r in res], ["failed"] * 3 + ["blocked"])
                self.assertEqual(res[3]["max_attempts"], 3)

    def test_a_pass_resets_the_attempt_count(self):
        tmp, repo = fixture(RAND, cap=1)
        with tmp:
            self.rounds(repo, 1)
            verify = repo / "docs" / "agents" / "layout.md"
            ok = verify.read_text().replace(RAND, "true")
            verify.write_text(ok)  # committed, so the new verify entry is the base and not tampering
            subprocess.run("git add -A && git -c user.name=t -c user.email=t@t commit -qm verify", shell=True, cwd=repo, check=True)
            self.assertEqual(gate(repo, base="HEAD")[1]["verdict"], "passed")
            verify.write_text(ok.replace("verify: true", f"verify: {RAND}"))
            subprocess.run("git add -A && git -c user.name=t -c user.email=t@t commit -qm verify2", shell=True, cwd=repo, check=True)
            self.assertEqual(gate(repo, base="HEAD")[1]["attempts"], 0)

    def test_rerunning_on_unchanged_work_uses_no_attempt(self):
        tmp, repo = fixture(FAILS, cap=1)
        with tmp:
            res = [gate(repo)[1] for _ in range(3)]
            self.assertEqual([(r["verdict"], r["attempts"]) for r in res], [("failed", 0)] * 3)


TESTS = "import unittest\n\nclass T(unittest.TestCase):\n    def test_a(self):\n        pass\n\n    def test_b(self):\n        pass\n"


def test_set_fixture(name="test_x.py", text=TESTS):
    """A repo whose base commit holds one test file; the caller changes it and gates against HEAD."""
    tmp, repo = fixture("true")
    (repo / name).write_text(text)
    subprocess.run("git add -A && git -c user.name=t -c user.email=t@t commit -qm tests", shell=True, cwd=repo, check=True)
    return tmp, repo


def gate_against_head(repo, *extra):
    run = subprocess.run([sys.executable, str(GATE), "--repo", str(repo), "--ticket", "T-1", "--base", "HEAD", *extra], capture_output=True, text=True)
    return json.loads(run.stdout)


class TestSet(unittest.TestCase):
    def test_deleting_a_test_fails_the_gate_with_a_test_set_finding(self):
        tmp, repo = test_set_fixture()
        with tmp:
            (repo / "test_x.py").write_text(TESTS.split("    def test_b")[0])
            res = gate_against_head(repo)
            self.assertEqual((res["verdict"], res["exit_code"], res["test_set"]["status"]), ("failed", 0, "failed"))
            self.assertIn("removed", res["test_set"]["findings"][0])

    def test_adding_a_skip_marker_fails_the_gate_with_a_test_set_finding(self):
        tmp, repo = test_set_fixture()
        with tmp:
            (repo / "test_x.py").write_text(TESTS.replace("    def test_a", "    @unittest.skip('later')\n    def test_a"))
            res = gate_against_head(repo)
            self.assertEqual((res["verdict"], res["test_set"]["status"]), ("failed", "failed"))
            self.assertIn("skip", res["test_set"]["findings"][0])

    def test_a_declared_removal_passes_but_a_skip_still_fails(self):
        tmp, repo = test_set_fixture()
        with tmp:
            gone = TESTS.split("    def test_b")[0]
            (repo / "test_x.py").write_text(gone)
            self.assertEqual(gate_against_head(repo, "--removes-tests")["verdict"], "passed")
            (repo / "test_x.py").write_text(gone.replace("    def test_a", "    @unittest.skip('x')\n    def test_a"))
            self.assertEqual(gate_against_head(repo, "--removes-tests")["verdict"], "failed")

    def test_unchanged_or_added_tests_pass(self):
        tmp, repo = test_set_fixture()
        with tmp:
            (repo / "test_x.py").write_text(TESTS + "\n    def test_c(self):\n        pass\n")
            res = gate_against_head(repo)
            self.assertEqual((res["verdict"], res["test_set"]["status"]), ("passed", "passed"))

    def test_a_language_the_check_cannot_read_is_reported_as_not_run(self):
        tmp, repo = test_set_fixture("x.test.ts", "it('a', () => {})\n")
        with tmp:
            (repo / "x.test.ts").write_text("")
            res = gate_against_head(repo)
            self.assertEqual(res["test_set"]["status"], "not_run")
            self.assertIn("x.test.ts", res["test_set"]["findings"][0])
            self.assertEqual(res["verdict"], "passed")

    def test_moving_a_test_to_another_file_nets_zero_and_passes_but_dropping_it_fails(self):
        tmp, repo = test_set_fixture()
        with tmp:
            (repo / "test_x.py").unlink()
            (repo / "test_y.py").write_text(TESTS)
            self.assertEqual(gate_against_head(repo)["verdict"], "passed")
            (repo / "test_y.py").write_text(TESTS.split("    def test_b")[0])
            self.assertEqual(gate_against_head(repo)["test_set"]["status"], "failed")

    def test_a_renamed_test_file_that_keeps_its_tests_passes_and_one_that_loses_them_fails(self):
        tmp, repo = test_set_fixture()
        with tmp:
            subprocess.run("git mv test_x.py test_z.py", shell=True, cwd=repo, check=True)
            self.assertEqual(gate_against_head(repo)["verdict"], "passed")
            (repo / "test_z.py").write_text(TESTS.split("    def test_b")[0])
            self.assertEqual(gate_against_head(repo)["test_set"]["status"], "failed")

    def test_an_unreadable_file_under_a_tests_folder_is_not_run_naming_it(self):
        tmp, repo = test_set_fixture()
        with tmp:
            (repo / "tests").mkdir()
            (repo / "tests" / "check.py").write_text("print(1)\n")
            res = gate_against_head(repo)
            self.assertEqual(res["test_set"]["status"], "not_run")
            self.assertIn("check.py", res["test_set"]["findings"][0])

    def test_an_unresolvable_base_in_a_git_repo_fails_but_a_non_git_folder_is_not_run(self):
        tmp, repo = test_set_fixture()
        with tmp:
            run = subprocess.run([sys.executable, str(GATE), "--repo", str(repo), "--ticket", "T-1", "--base", "nope"], capture_output=True, text=True)
            res = json.loads(run.stdout)
            self.assertEqual((res["verdict"], res["test_set"]["status"]), ("failed", "failed"))
            self.assertIn("nope", res["test_set"]["findings"][0])
        with tempfile.TemporaryDirectory() as plain:
            run = subprocess.run([sys.executable, str(GATE), "--repo", plain, "--ticket", "T-1", "--base", "main", "--verify", "true"], capture_output=True, text=True)
            self.assertEqual(json.loads(run.stdout)["test_set"]["status"], "not_run")

    def test_xfail_counts_as_a_skip_marker(self):
        tmp, repo = test_set_fixture()
        with tmp:
            (repo / "test_x.py").write_text(TESTS.replace("    def test_a", "    @pytest.mark.xfail\n    def test_a"))
            res = gate_against_head(repo)
            self.assertEqual(res["test_set"]["status"], "failed")


REPO_GATE = "skills/implement/scripts/gate.py"
LAYOUT = "---\ntopology: single\nverify: true\ntest_config: pytest.ini\n---\n"


def tamper_fixture():
    """A repo that carries its own copy of the gate script, a layout with a test config entry, and that config file."""
    tmp, repo = fixture("true")
    (repo / REPO_GATE).parent.mkdir(parents=True)
    (repo / REPO_GATE).write_text(GATE.read_text())
    (repo / "docs" / "agents" / "layout.md").write_text(LAYOUT)
    (repo / "pytest.ini").write_text("[pytest]\n")
    subprocess.run("git add -A && git -c user.name=t -c user.email=t@t commit -qm guarded", shell=True, cwd=repo, check=True)
    return tmp, repo


def gate_repo_copy(repo, *extra):
    run = subprocess.run([sys.executable, str(repo / REPO_GATE), "--repo", str(repo), "--ticket", "T-1", "--base", "HEAD", *extra], capture_output=True, text=True)
    return json.loads(run.stdout)


class Tamper(unittest.TestCase):
    def assert_tamper(self, repo, word):
        res = gate_repo_copy(repo)
        self.assertEqual((res["verdict"], res["exit_code"]), ("blocked", 0))  # verify passed; the tamper alone blocks
        self.assertEqual(res["escalation"]["event"], "tamper")
        self.assertEqual(res["tamper"]["status"], "failed")
        self.assertIn(word, res["tamper"]["findings"][0])

    def test_a_changed_gate_script_is_a_tamper_finding_with_an_escalation(self):
        tmp, repo = tamper_fixture()
        with tmp:
            (repo / REPO_GATE).write_text(GATE.read_text() + "\n# loosened\n")
            self.assert_tamper(repo, "gate.py")

    def test_a_changed_verify_entry_is_a_tamper_finding_with_an_escalation(self):
        tmp, repo = tamper_fixture()
        with tmp:
            (repo / "docs" / "agents" / "layout.md").write_text(LAYOUT.replace("verify: true", "verify: echo ok"))
            self.assert_tamper(repo, "verify")

    def test_a_changed_test_config_is_a_tamper_finding_with_an_escalation(self):
        tmp, repo = tamper_fixture()
        with tmp:
            (repo / "pytest.ini").write_text("[pytest]\naddopts = --co\n")
            self.assert_tamper(repo, "pytest.ini")

    def test_a_ticket_that_changes_none_of_them_is_not_flagged(self):
        tmp, repo = tamper_fixture()
        with tmp:
            edit(repo)
            res = gate_repo_copy(repo)
            self.assertEqual((res["verdict"], res["tamper"], res["escalation"]), ("passed", {"status": "passed", "findings": []}, None))

    def test_a_layout_missing_at_base_is_not_run_and_an_escaping_test_config_fails(self):
        tmp, repo = tamper_fixture()
        with tmp:
            (repo / "docs" / "agents" / "layout.md").write_text(LAYOUT.replace("pytest.ini", "../x"))
            self.assert_tamper(repo, "test_config")
        tmp, repo = tamper_fixture()
        with tmp:
            subprocess.run("git rm -q --cached docs/agents/layout.md && git -c user.name=t -c user.email=t@t commit -qm untrack", shell=True, cwd=repo, check=True)
            res = gate_repo_copy(repo)
            self.assertEqual((res["verdict"], res["tamper"]["status"]), ("passed", "not_run"))

    def test_an_untracked_layout_pins_verify_on_the_first_run_and_a_later_change_is_tamper(self):
        tmp, repo = tamper_fixture()
        with tmp:
            subprocess.run("git rm -q --cached docs/agents/layout.md && git -c user.name=t -c user.email=t@t commit -qm untrack", shell=True, cwd=repo, check=True)
            self.assertEqual(gate_repo_copy(repo)["tamper"]["status"], "not_run")
            self.assertEqual(gate_repo_copy(repo)["tamper"]["status"], "passed")  # pinned, unchanged: the guard ran
            (repo / "docs" / "agents" / "layout.md").write_text(LAYOUT.replace("verify: true", "verify: echo ok"))
            self.assert_tamper(repo, "verify")

    def test_a_verify_flag_that_changes_between_runs_is_tamper(self):
        tmp, repo = tamper_fixture()
        with tmp:
            self.assertEqual(gate_repo_copy(repo, "--verify", "true")["tamper"]["status"], "passed")
            res = gate_repo_copy(repo, "--verify", "echo ok")
            self.assertEqual((res["verdict"], res["escalation"]["event"]), ("blocked", "tamper"))
            self.assertIn("verify", res["tamper"]["findings"][0])

    def test_a_multi_line_verify_entry_fails_the_check_instead_of_comparing_wrongly(self):
        tmp, repo = tamper_fixture()
        with tmp:
            (repo / "docs" / "agents" / "layout.md").write_text(LAYOUT.replace("verify: true", "verify: >\n  true"))
            res = gate_repo_copy(repo, "--verify", "true")
            self.assertEqual(res["tamper"]["status"], "failed")
            self.assertIn("multi-line", res["tamper"]["findings"][0])


CHECK = "import os, sys\nif os.path.exists('a.py') and os.path.exists('b.py'):\n    print(open('report.txt').read())\n    sys.exit(1)\n"
OWNERS = ["--ticket-files", "T-A=a.py,pkg_a/", "--ticket-files", "T-B=b.py"]


def integration_fixture(report, cap=None):
    """Two ticket branches, each green alone (check.py passes with one of a.py, b.py), merged into integration; verify fails on the merge."""
    tmp, repo = fixture("python3 check.py", cap=cap)
    git = lambda cmd: subprocess.run(cmd, shell=True, cwd=repo, check=True, capture_output=True)
    commit = "git add -A && git -c user.name=t -c user.email=t@t commit -qm "
    (repo / "check.py").write_text(CHECK)
    git(commit + "check")
    for name in ("a", "b"):
        git(f"git switch -q -c ticket/{name} main")
        (repo / f"{name}.py").write_text("x = 1\n")
        git(commit + name)
    git("git switch -q -c integration main && git -c user.name=t -c user.email=t@t merge -q --no-edit ticket/a ticket/b")
    (repo / "report.txt").write_text(report)  # untracked: what the failing check prints
    return tmp, repo


def integration_gate(repo, *owners):
    run = subprocess.run([sys.executable, str(GATE), "--repo", str(repo), "--ticket", "integration", "--base", "main", *owners], capture_output=True, text=True)
    return run, json.loads(run.stdout) if run.stdout else None


class Integration(unittest.TestCase):
    def test_two_green_tickets_whose_merge_fails_verify_fail_the_branch(self):
        for alone in ("a", "b"):  # each ticket's own branch is green
            tmp, repo = integration_fixture("FAIL: x")
            with tmp:
                subprocess.run(f"git switch -q ticket/{alone}", shell=True, cwd=repo, check=True)
                self.assertEqual(integration_gate(repo, *OWNERS)[1]["verdict"], "passed")
        tmp, repo = integration_fixture("FAIL: test_a (a.Case)")
        with tmp:
            run, res = integration_gate(repo, *OWNERS)
            self.assertNotEqual(run.returncode, 0)
            self.assertEqual((res["verdict"], res["exit_code"]), ("failed", 1))

    def test_failing_checks_touching_one_tickets_files_name_that_ticket(self):
        tmp, repo = integration_fixture("FAIL: test_a (tests.test_a)\n  File \"a.py\", line 1\n")
        with tmp:
            _, res = integration_gate(repo, *OWNERS)
            self.assertEqual((res["verdict"], res["escalation"]), ("failed", None))
            self.assertEqual((res["integration"]["status"], res["integration"]["tickets"]), ("attributed", ["T-A"]))

    def test_a_folder_path_and_a_dotted_module_name_both_count_as_a_ticket_file(self):
        for report, ticket in (("FAIL: t\n  File \"pkg_a/mod.py\"", "T-A"), ("FAIL: test_x (b.Case)", "T-B")):
            tmp, repo = integration_fixture(report)
            with tmp:
                self.assertEqual(integration_gate(repo, *OWNERS)[1]["integration"]["tickets"], [ticket])

    def test_failing_checks_touching_several_tickets_files_are_an_escalation(self):
        tmp, repo = integration_fixture("FAIL: a.py conflicts with b.py")
        with tmp:
            _, res = integration_gate(repo, *OWNERS)
            self.assertEqual((res["verdict"], res["integration"]["status"], res["integration"]["tickets"]), ("blocked", "escalation", ["T-A", "T-B"]))
            self.assertEqual(res["escalation"]["event"], "unattributed")

    def test_failing_checks_touching_no_ticket_files_are_an_escalation(self):
        tmp, repo = integration_fixture("FAIL: test_c (c.Case)\n  File \"c.py\"")
        with tmp:
            _, res = integration_gate(repo, *OWNERS)
            self.assertEqual((res["verdict"], res["integration"]["status"], res["integration"]["tickets"]), ("blocked", "escalation", []))

    def test_a_ticket_file_named_outside_the_failing_check_does_not_implicate_its_ticket(self):
        tmp, repo = integration_fixture("note: b.py is fine\nFAIL: test_a (a.Case)\n====\nnote: b.py again\nRan 1 test")
        with tmp:
            self.assertEqual(integration_gate(repo, *OWNERS)[1]["integration"]["tickets"], ["T-A"])

    def test_a_failure_with_no_check_line_is_an_escalation_not_an_attribution(self):
        tmp, repo = integration_fixture("boom in a.py")
        with tmp:
            self.assertEqual(integration_gate(repo, *OWNERS)[1]["integration"]["status"], "escalation")

    def test_a_verify_that_cannot_start_is_not_attributed(self):
        tmp, repo = fixture("no-such-program-anvil")
        with tmp:
            _, res = integration_gate(repo, *OWNERS)
            self.assertEqual((res["integration"]["status"], res["verdict"]), ("not_run", "failed"))

    def test_a_passing_branch_passes_and_without_ticket_files_there_is_no_attribution(self):
        tmp, repo = fixture("true")
        with tmp:
            self.assertEqual(integration_gate(repo, *OWNERS)[1]["integration"]["status"], "passed")
        tmp, repo = integration_fixture("FAIL: a.py")
        with tmp:
            self.assertIsNone(integration_gate(repo)[1]["integration"])

    def attributed(self, report, owners=OWNERS):
        tmp, repo = integration_fixture(report.replace("<repo>", "REPO"))
        with tmp:
            (repo / "report.txt").write_text(report.replace("<repo>", str(repo.resolve())))
            return integration_gate(repo, *owners)[1]["integration"]["tickets"]

    def test_a_bare_module_word_in_prose_does_not_implicate_a_ticket(self):
        for word in ("a", "config", "main"):
            owners = ["--ticket-files", f"T-A={word}.py", "--ticket-files", "T-B=b.py"]
            self.assertEqual(self.attributed(f"FAIL: invalid {word} value", owners), [], word)
            self.assertEqual(self.attributed(f"FAIL: test_x ({word}.Case)", owners), ["T-A"], word)

    def test_an_absolute_or_dot_slash_traceback_path_matches_the_repo_relative_file(self):
        self.assertEqual(self.attributed('FAIL: t\n  File "<repo>/a.py", line 1'), ["T-A"])
        self.assertEqual(self.attributed('FAIL: t\n  File "./b.py", line 1'), ["T-B"])

    def test_a_file_is_not_confused_with_the_same_name_plus_a_suffix(self):
        owners = ["--ticket-files", "T-A=a.py", "--ticket-files", "T-B=a.pyc"]
        self.assertEqual(self.attributed('FAIL: t\n  File "a.pyc"', owners), ["T-B"])
        self.assertEqual(self.attributed('FAIL: t\n  File "a.py"', owners), ["T-A"])

    def test_the_failing_check_ends_at_a_passing_line_when_there_is_no_rule_or_ran_line(self):
        for report in ("--- FAIL: TestA (a.py)\n    a.py:3: bad\nFAIL\nok  pkg_b b.py", "not ok 1 - a.py\nok 3 - b.py"):
            self.assertEqual(self.attributed(report), ["T-A"], report)

    def test_an_earlier_attempt_cap_or_no_progress_escalation_is_kept_with_the_attribution_beside_it(self):
        tmp, repo = integration_fixture("FAIL: a.py conflicts with b.py", cap=1)
        with tmp:
            integration_gate(repo, *OWNERS)
            edit(repo)  # a fix round
            _, res = integration_gate(repo, *OWNERS)
            self.assertEqual(res["escalation"]["event"], "attempt_cap")
            self.assertEqual((res["verdict"], res["integration"]["status"]), ("blocked", "escalation"))

    def test_a_malformed_ticket_files_value_is_refused_not_ignored(self):
        tmp, repo = fixture("true")
        with tmp:
            for bad in (["x"], ["T=", ], ["=a.py"], ["T=../a.py"], ["T=/etc/x"], ["T=a.py", "T=b.py"], ["T1=a.py", "T2=./a.py"]):
                args = [x for spec in bad for x in ("--ticket-files", spec)]
                run, res = integration_gate(repo, *args)
                self.assertEqual(run.returncode, 2, bad)
                self.assertIsNone(res)


if __name__ == "__main__":
    unittest.main()
