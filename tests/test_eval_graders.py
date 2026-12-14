"""The eval graders must accept a known-good output and reject known-bad ones, or the evals prove nothing."""
import re
import sys
import os
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "evals"))
import fixture, graders  # noqa: E402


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
        return [("01-a", fm("01-a", "api", "US-01", delivers="[US-02]"), BODY),
                ("02-w", fm("02-w", "web", "US-03", "[{id: 01-a, type: merge}]"), BODY)]

    def test_good_passes(self):
        self.assertEqual(self.grade(self.good()), [])

    def test_uncovered_story(self):
        t = self.good()
        t[0] = ("01-a", fm("01-a", "api", "US-01"), BODY)
        self.assertTrue(any("US-02" in f for f in self.grade(t)))

    def test_web_not_blocked_by_api(self):
        t = self.good()
        t[1] = ("02-w", fm("02-w", "web", "US-03"), BODY)
        self.assertTrue(any("not blocked" in f for f in self.grade(t)))

    def test_cycle(self):
        t = [("01-a", fm("01-a", "api", "US-01", "[{id: 02-w, type: merge}]", "[US-02]"), BODY),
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


class ConfigGrader(unittest.TestCase):
    def run_first(self, *args):
        import os, subprocess
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(__import__("shutil").rmtree, tmp)
        machine = tmp / "machine"
        script = str(ROOT / "skills/config/scripts/machine.py")
        env = {**os.environ, "HOME": str(tmp / "home"), "BEDROCK_HOME": str(machine)}
        for a in (["--isolation", "branch"], ["--language", "kotlin", "--design", "hexagonal,ddd", "--guideline", "kotlin-backend"]):
            subprocess.run(["python3", "-B", script, *a], env=env, check=True, capture_output=True)
        return machine

    def test_good_run_passes_and_gaps_are_caught(self):
        machine = self.run_first()
        report = "validation: ok"
        self.assertEqual(graders.grade_config(machine, report, None), [])
        self.assertIn("report does not show the validation result", graders.grade_config(machine, "done", None))
        (machine / "config.yaml").write_text("isolation: worktree\nlanguages: {}\n")
        self.assertEqual(len(graders.grade_config(machine, report, None)), 2)
        (machine / "README.md").unlink()
        self.assertIn("README.md missing", graders.grade_config(machine, report, None))

    def test_real_home_bedrock_touched_during_the_eval_fails(self):
        machine = self.run_first()
        home = machine.parent / "home"  # a temporary HOME, never the real one
        home.mkdir()
        old = os.environ.get("HOME")
        os.environ["HOME"] = str(home)
        self.addCleanup(lambda: os.environ.__setitem__("HOME", old) if old else os.environ.pop("HOME", None))
        before = graders.home_state()
        self.assertEqual(graders.grade_config(machine, "validation: ok", before), [])
        (home / ".bedrock").mkdir()
        (home / ".bedrock" / "config.yaml").write_text("isolation: worktree\n")
        self.assertIn("the real ~/.bedrock changed during the eval", graders.grade_config(machine, "validation: ok", before))
        mid = graders.home_state()
        (home / ".bedrock" / "config.yaml").write_text("isolation: branch\n")
        self.assertIn("the real ~/.bedrock changed during the eval", graders.grade_config(machine, "validation: ok", mid))


if __name__ == "__main__":
    unittest.main()
