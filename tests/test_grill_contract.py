"""Contract tests for skills/grill/SKILL.md (ISSUES-2).

The skill is a prompt, so these pin the rules that break silently when the file is edited:
what research answered is shown and restorable, the closing table's "how" values, the
search-everywhere rule before "not found", and the verification of claims about existing code.
"""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
grill = (ROOT / "skills/grill/SKILL.md").read_text()


def section(text, heading):
    """Body of the '## heading' section, up to the next '## '."""
    m = re.search(rf"^## {re.escape(heading)}[^\n]*\n(.*?)(?=^## |\Z)", text, re.S | re.M)
    assert m, f"no section {heading!r}"
    return m.group(1)


def step(n):
    """Body of numbered step n of '## Steps', up to the next numbered step."""
    m = re.search(rf"^{n}\. (.*?)(?=^\d+\. |\Z)", section(grill, "Steps"), re.S | re.M)
    assert m, f"no step {n}"
    return m.group(1)


class ResearchAnswers(unittest.TestCase):
    def test_round_lists_research_answered_questions_with_repo_citation(self):
        rnd = section(grill, "Presenting a round")
        self.assertIn("answered by research", rnd)
        self.assertIn("one-line answer", rnd)
        self.assertIn("names its repo", rnd)

    def test_user_can_restore_an_answered_question(self):
        rnd = section(grill, "Presenting a round")
        self.assertRegex(rnd, r"restore")
        self.assertIn("next round", rnd[rnd.index("restore"):])

    def test_list_does_not_count_against_the_question_cap(self):
        rnd = section(grill, "Presenting a round")
        self.assertRegex(rnd, r"not a question[^.]*does not count[^.]*4")


class ClosingTable(unittest.TestCase):
    def test_how_column_has_the_four_values_and_each_question_ends_in_one(self):
        closing = section(grill, "Closing")
        for how in ("clicked recommendation", "written answer", "answered by research", "dropped by user"):
            self.assertIn(how, closing)
        self.assertIn("exactly one", closing)


class SearchEverywhere(unittest.TestCase):
    def test_step_2_searches_every_repo_from_its_own_root_and_skips_scratch_dirs(self):
        s2 = step(2)
        self.assertIn("every repo", s2)
        self.assertIn("its own root", s2)
        self.assertIn("whole root", s2)
        self.assertIn(".worktrees/", s2)
        self.assertIn(".scratch/", s2)

    def test_unreadable_repo_is_not_checked_never_not_found(self):
        s2 = step(2)
        self.assertIn("`not checked`", s2)
        self.assertRegex(s2, r"never `not found`")

    def test_step_3_fact_checks_follow_the_same_search_rule(self):
        s3 = step(3)
        self.assertIn("step 2", s3)
        self.assertRegex(s3, r"not found")

    def test_checking_a_users_claim_stays_with_domain_modeling(self):
        self.assertIn("`domain-modeling`", step(2) + step(3))


class VerifyClaims(unittest.TestCase):
    def test_claims_are_classified_with_repo_and_path(self):
        s2 = step(2)
        for word in ("`verified`", "`unverified`", "`contradicted`", "path"):
            self.assertIn(word, s2)

    def test_unverified_and_contradicted_claims_become_questions_in_the_next_round(self):
        s2 = step(2)
        self.assertRegex(s2, r"(?s)`unverified`.*`contradicted`.*question.*next round")

    def test_step_2_says_the_finding_is_cited_in_the_recommended_answer(self):
        self.assertIn("cited in your recommended answer", step(2))

    def test_cross_repo_claims_need_evidence_from_both_sides(self):
        self.assertIn("both sides", step(2))

    def test_spec_gets_no_new_section(self):
        self.assertIn("no new section", step(2))


class Unchanged(unittest.TestCase):
    def test_greenfield_still_skips_step_2(self):
        self.assertIn("skip for greenfield", step(2))

    def test_no_other_interview_rules_or_file_formats(self):
        self.assertIn("add no other interview rules or file formats", grill)


if __name__ == "__main__":
    unittest.main()
