import unittest
from engine import report, review_clarifications, sample_decisions
from test_release_behavior import REQUEST, answers


class SelectionAlignmentTests(unittest.TestCase):
    def test_compensation_and_sourcing_explain_next_steps(self):
        values = answers()
        review = review_clarifications(REQUEST, sample_decisions(), values, "ai")
        result = report(REQUEST, sample_decisions(), values, "ai", None,
                        acknowledged_unknowns={"budget"},
                        acknowledged_issues={issue["id"] for issue in review["issues"]})
        self.assertTrue(result["compensation"]["upward_factors"])
        self.assertTrue(result["compensation"]["downward_factors"])
        self.assertTrue(result["discovery"]["source_organizations"])
        self.assertIn("unverified", result["discovery"]["organization_caveat"])

    def test_knockout_checks_require_human_evidence(self):
        values = answers()
        review = review_clarifications(REQUEST, sample_decisions(), values, "ai")
        result = report(REQUEST, sample_decisions(), values, "ai", None,
                        acknowledged_unknowns={"budget"},
                        acknowledged_issues={issue["id"] for issue in review["issues"]})
        checks = result["selection"]["knockout_checks"]
        self.assertEqual({c["skill"] for c in checks}, {"Python", "REST APIs"})
        self.assertTrue(all("human" in c["decision"] for c in checks))

    def test_museum_sourcing_has_relevant_networks(self):
        custom = {"title": "Museum Collections Conservator", "industry": "Museums",
                  "responsibilities": "Assess paper archives", "must_have_skills": "Paper conservation"}
        values = answers(scope="Assess paper archives", skills="Must-have: Paper conservation")
        review = review_clarifications(REQUEST, sample_decisions(), values, "custom", custom)
        result = report(REQUEST, sample_decisions(), values, "custom", None, custom_role=custom,
                        acknowledged_unknowns={"budget"},
                        acknowledged_issues={issue["id"] for issue in review["issues"]})
        names = {item["name"] for item in result["discovery"]["source_organizations"]}
        self.assertIn("ICOM-CC", names)
        self.assertIn("American Institute for Conservation", names)

    def test_assessment_uses_confirmed_skills_and_scope(self):
        values = answers(outcome="Reduce support triage time by 20%",
                         scope="Integrate support REST APIs",
                         skills="Must-have: Python, REST APIs; trainable: Kubernetes")
        review = review_clarifications(REQUEST, sample_decisions(), values, "ai")
        result = report(REQUEST, sample_decisions(), values, "ai", None,
                        acknowledged_unknowns={"budget"},
                        acknowledged_issues={issue["id"] for issue in review["issues"]})
        task = result["selection"]["assessment"]["task"]
        self.assertIn("Python", task)
        self.assertIn("REST APIs", task)
        self.assertNotIn("tool-calling", task)
        self.assertNotIn("Kubernetes", task)
        questions = result["selection"]["screening_questions"]
        self.assertTrue(any("Python" in q["question"] for q in questions))
        self.assertFalse(any("tool-using" in q["question"] for q in questions))
        self.assertIn("Python", result["candidate_target"]["minimum_viable_profile"]["summary"])
