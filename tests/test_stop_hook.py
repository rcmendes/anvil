"""The Stop hook is a backstop: it calls the gate script in a dispatched run and never owns the attempt cap.

Every test builds a throwaway repo in a temp folder (see test_gate.fixture); nothing here touches the real repo.
"""
import json
import subprocess
import sys
import unittest
from pathlib import Path

from test_gate import GATE, edit, fixture

HOOK = Path(__file__).resolve().parent.parent / "skills" / "implement" / "scripts" / "stop_hook.py"
FAILS = "sh -c 'echo \"FAIL: test_a\"; exit 1'"


def dispatch(repo, marker=None):
    (repo / ".scratch").mkdir(exist_ok=True)
    (repo / ".scratch" / "dispatch.json").write_text(marker or json.dumps({"ticket": "T-1", "base": "main"}))


def hook(repo, active=False, stdin=None):
    payload = stdin if stdin is not None else json.dumps({"cwd": str(repo), "stop_hook_active": active})
    return subprocess.run([sys.executable, str(HOOK)], input=payload, capture_output=True, text=True)


def result(repo):
    return repo / ".scratch" / "gate" / "T-1.json"


class StopHook(unittest.TestCase):
    def test_a_passing_gate_writes_its_result_file_and_lets_claude_stop(self):
        tmp, repo = fixture("true")
        with tmp:
            dispatch(repo)
            run = hook(repo)
            self.assertEqual(run.returncode, 0, run.stderr)
            self.assertEqual(json.loads(result(repo).read_text())["verdict"], "passed")

    def test_a_failing_gate_exits_2_with_the_reason_on_stderr(self):
        tmp, repo = fixture(FAILS)
        with tmp:
            dispatch(repo)
            run = hook(repo)
            self.assertEqual(run.returncode, 2)
            self.assertIn("FAIL: test_a", run.stderr)

    def test_stop_hook_active_exits_0_without_running_the_gate(self):
        tmp, repo = fixture(FAILS)
        with tmp:
            dispatch(repo)
            self.assertEqual(hook(repo, active=True).returncode, 0)
            self.assertFalse(result(repo).exists())

    def test_outside_a_dispatched_run_the_hook_does_nothing(self):
        tmp, repo = fixture(FAILS)
        with tmp:
            self.assertEqual(hook(repo).returncode, 0)
            self.assertFalse(result(repo).exists())

    def test_the_attempt_cap_is_the_gate_scripts_and_a_blocked_gate_lets_claude_stop(self):
        tmp, repo = fixture(FAILS, cap=1)
        with tmp:
            dispatch(repo)
            self.assertEqual(hook(repo).returncode, 2)  # the build round
            edit(repo)
            run = hook(repo)  # fix round 1 reaches the cap
            self.assertEqual(run.returncode, 0)
            self.assertEqual(json.loads(result(repo).read_text())["escalation"]["event"], "attempt_cap")
            self.assertIn("blocked", run.stderr)

    def test_a_dispatch_file_that_cannot_be_read_is_a_failure_not_a_pass(self):
        for marker in ("not json", json.dumps({"ticket": "T-1"}), json.dumps({"ticket": "", "base": "main"})):
            tmp, repo = fixture("true")
            with tmp:
                dispatch(repo, marker)
                run = hook(repo)
                self.assertEqual(run.returncode, 2, marker)
                self.assertIn("gate did not run", run.stderr)
                self.assertFalse(result(repo).exists())

    def test_a_non_boolean_removes_tests_is_a_bad_dispatch_file(self):
        tmp, repo = fixture("true")
        with tmp:
            dispatch(repo, json.dumps({"ticket": "T-1", "base": "main", "removes_tests": "yes"}))
            run = hook(repo)
            self.assertEqual(run.returncode, 2)
            self.assertIn("removes_tests", run.stderr)
            self.assertFalse(result(repo).exists())

    def test_the_hook_after_a_passing_verify_flag_gate_leaves_the_result_passed(self):
        tmp, repo = fixture("true")
        with tmp:
            gate = [sys.executable, str(GATE), "--repo", str(repo), "--ticket", "T-1", "--base", "main", "--verify", "true"]
            self.assertEqual(subprocess.run(gate, capture_output=True, text=True).returncode, 0)
            dispatch(repo, json.dumps({"ticket": "T-1", "base": "main", "verify": "true"}))
            run = hook(repo)
            self.assertEqual(run.returncode, 0, run.stderr)
            self.assertEqual(json.loads(result(repo).read_text())["verdict"], "passed")

    def test_a_verify_only_in_the_marker_is_what_the_hook_runs(self):
        tmp, repo = fixture("true")
        with tmp:
            layout = repo / "docs" / "agents" / "layout.md"
            layout.write_text(layout.read_text().replace("verify: true\n", ""))
            subprocess.run("git add -A && git -c user.name=t -c user.email=t@t commit -q --amend --no-edit", shell=True, cwd=repo, check=True)
            dispatch(repo, json.dumps({"ticket": "T-1", "base": "main", "verify": "true"}))
            self.assertEqual(hook(repo).returncode, 0)
            self.assertEqual(json.loads(result(repo).read_text())["verdict"], "passed")

    def test_a_bad_verify_in_the_marker_is_a_bad_dispatch_file(self):
        tmp, repo = fixture("true")
        with tmp:
            for bad in ("", 1, ["true"]):
                dispatch(repo, json.dumps({"ticket": "T-1", "base": "main", "verify": bad}))
                run = hook(repo)
                self.assertEqual(run.returncode, 2, bad)
                self.assertIn("verify", run.stderr)
                self.assertFalse(result(repo).exists())

    def test_a_gate_that_crashes_gives_one_clear_line_not_a_traceback(self):
        tmp, repo = fixture("true")
        with tmp:
            (repo / "docs" / "agents" / "layout.md").unlink()
            subprocess.run("git add -A && git -c user.name=t -c user.email=t@t commit -qm nolayout --allow-empty", shell=True, cwd=repo, check=True)
            dispatch(repo, json.dumps({"ticket": "T-1", "base": "no-such-ref"}))
            run = hook(repo)
            self.assertEqual(run.returncode, 2)
            self.assertIn("the gate did not run", run.stderr)
            self.assertNotIn("Traceback", run.stderr)
            self.assertEqual(len(run.stderr.strip().splitlines()), 1)

    def test_a_missing_git_is_not_a_dispatched_run(self):
        tmp, repo = fixture("true")
        with tmp:
            dispatch(repo)
            payload = json.dumps({"cwd": str(repo)})
            run = subprocess.run([sys.executable, str(HOOK)], input=payload, capture_output=True, text=True, env={"PATH": ""})
            self.assertEqual(run.returncode, 0)
            self.assertIn("git could not run", run.stderr)
            self.assertNotIn("Traceback", run.stderr)

    def test_unreadable_hook_input_says_so(self):
        tmp, repo = fixture("true")
        with tmp:
            for payload in ("", "[]", json.dumps({"stop_hook_active": False})):
                run = hook(repo, stdin=payload)
                self.assertEqual(run.returncode, 1, payload)
                self.assertIn("unreadable hook input", run.stderr)


if __name__ == "__main__":
    unittest.main()
