import unittest
from datetime import date
from engine import FIELDS, report, review_clarifications, sample_decisions
from compensation import evaluate_compensation

REQUEST = "We need an AI engineer to help us build agent workflows."

def answers(**changes):
    values = dict(outcome="Reduce support triage time by 20%", scope="Integrate support APIs with human approval",
                  seniority="Junior", employment="Full-time", location="Chennai, India",
                  skills="Must-have: Python, REST APIs; trainable: Kubernetes",
                  budget="", timeline="Within 90 days")
    return values | changes

def context(**changes):
    return dict(role="AI Engineer (production)", level="Early career", experience_range="2–4 years", geography="India",
                employment="Full-time", currency="INR", period="annual", basis="total compensation") | changes

def evidence(**changes):
    return dict(low=2200000, high=3800000, currency="INR", period="annual", basis="total compensation",
                source="Instahyre", source_date="2026-05-14", geography="India",
                role_title="AI Engineer (production)", role_level="Early career",
                employment_type="Full-time", source_type="external benchmark", source_id="instahyre-ai-early") | changes

class ReleaseBehavior(unittest.TestCase):
    def test_new_contradiction_in_clarification_requires_review(self):
        values = answers(location="Fully remote and onsite every day")
        review = review_clarifications(REQUEST, sample_decisions(), values, "ai")
        self.assertIn("location_conflict", {i["id"] for i in review["issues"]})
        with self.assertRaises(ValueError):
            report(REQUEST, sample_decisions(), values, "ai", None,
                   acknowledged_unknowns={"budget"}, acknowledged_issues=set())

    def test_vague_answers_do_not_resolve_scope(self):
        review = review_clarifications(REQUEST, sample_decisions(), answers(outcome="Improve things", scope="Agent workflows"), "ai")
        self.assertIn("role_scope", {i["id"] for i in review["issues"]})

    def test_custom_role_constraints_are_reviewed(self):
        custom = dict(title="Conservator", responsibilities="Work onsite every day", must_have_skills="Paper conservation")
        review = review_clarifications(REQUEST, sample_decisions(), answers(location="Fully remote"), "custom", custom)
        self.assertIn("location_conflict", {i["id"] for i in review["issues"]})

    def test_trainable_never_becomes_required(self):
        values = answers()
        review = review_clarifications(REQUEST, sample_decisions(), values, "ai")
        result = report(REQUEST, sample_decisions(), values, "ai", None, acknowledged_unknowns={"budget"},
                        acknowledged_issues={i["id"] for i in review["issues"]})
        self.assertIn("Kubernetes", result["role"]["preferred_skills"])
        self.assertNotIn("Kubernetes", result["role"]["must_have_skills"])
        self.assertNotIn("Kubernetes", result["discovery"]["boolean_search"])
        self.assertNotIn("Kubernetes", str(result["selection"]["resume_filters"]))
        self.assertNotIn("Kubernetes", str(result["selection"]["assessment"]))
        self.assertIn("Python", result["discovery"]["boolean_search"])
        self.assertIn("broadened_search", result["discovery"])

    def test_incompatible_evidence_never_recommends(self):
        for change in (dict(source_date="2099-01-01"), dict(geography="United States"),
                       dict(role_level="Executive"), dict(role_title="Chief Technology Officer"),
                       dict(currency="USD"), dict(period="monthly"), dict(employment_type="Contract"),
                       dict(source_type="unrecognized")):
            with self.subTest(change=change):
                result = evaluate_compensation(evidence(**change), context(), today=date(2026, 12, 15))
                self.assertIsNone(result["range"])
                self.assertTrue(result["limitations"])

    def test_internal_budget_is_not_market_evidence(self):
        result = evaluate_compensation(evidence(source_type="approved internal budget", source_id="",
                                               source="Approved requisition 123"), context(), today=date(2026, 12, 15))
        self.assertEqual(result["range"], [2200000, 3800000])
        self.assertEqual(result["range_kind"], "approved internal budget")

    def test_reviewed_market_record_requires_exact_scope(self):
        result = evaluate_compensation(None, context(), today=date(2026, 12, 15))
        self.assertEqual(result["range"], [2200000, 3800000])
        self.assertEqual(result["range_kind"], "directional market benchmark")
        self.assertIn("employment", result["limitations"].lower())
        self.assertIsNone(evaluate_compensation(None, context(role="Museum Conservator"), today=date(2026, 12, 15))["range"])

    def test_custom_role_has_domain_relevant_selection(self):
        custom = dict(title="Museum Collections Conservator", industry="Museum conservation",
                      responsibilities="Assess and stabilize paper archives", must_have_skills="Paper conservation",
                      preferred_skills="Digital cataloging")
        values = answers(scope="Assess and stabilize paper archives", skills="Must-have: Paper conservation",
                         seniority="Independent specialist", location="Chennai, India")
        review = review_clarifications(REQUEST, sample_decisions(), values, "custom", custom)
        result = report(REQUEST, sample_decisions(), values, "custom", None, custom_role=custom,
                        acknowledged_unknowns={"budget"}, acknowledged_issues={i["id"] for i in review["issues"]})
        content = str(result["candidate_target"]) + str(result["discovery"]) + str(result["selection"])
        for irrelevant in ("Shipped systems", "open-source groups", "technical discussion"):
            self.assertNotIn(irrelevant, content)

if __name__ == "__main__":
    unittest.main()
