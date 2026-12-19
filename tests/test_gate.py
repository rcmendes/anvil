"""The gate script runs a repo's verify command itself and records one JSON result.

Every test builds a throwaway repo in a temp folder; nothing here touches the real repo.
"""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

GATE = Path(__file__).resolve().parent.parent / "skills" / "implement" / "scripts" / "gate.py"


def fixture(verify):
    tmp = tempfile.TemporaryDirectory()
    repo = Path(tmp.name)
    (repo / "docs" / "agents").mkdir(parents=True)
    (repo / "docs" / "agents" / "layout.md").write_text(f"---\ntopology: single\nisolation: worktree\nverify: {verify}\n---\nOne repo.\n")
    return tmp, repo


def gate(repo, ticket="T-1", base="main"):
    run = subprocess.run([sys.executable, str(GATE), "--repo", str(repo), "--ticket", ticket, "--base", base], capture_output=True, text=True)
    result = repo / ".scratch" / "gate" / f"{ticket}.json"
    return run, json.loads(result.read_text()) if result.exists() else None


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


if __name__ == "__main__":
    unittest.main()
