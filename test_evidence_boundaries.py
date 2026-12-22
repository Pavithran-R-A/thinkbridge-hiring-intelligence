import unittest
from datetime import date
from compensation import RECORDS, evaluate_compensation


class EvidenceBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.record = RECORDS[0]
        self.context = {
            "role": self.record["role_title"], "level": self.record["role_level"],
            "experience_range": self.record["experience_band"],
            "geography": self.record["geography"], "employment": "Full-time",
            "currency": self.record["currency"], "period": self.record["period"],
            "basis": self.record["basis"],
        }

    def test_future_reviewed_record_abstains(self):
        result = evaluate_compensation(None, self.context, today=date(2026, 1, 1))
        self.assertIsNone(result["range"])

    def test_unspecified_source_cannot_support_contract(self):
        evidence = dict(self.record, employment_type="Contract")
        evidence = {k: v for k, v in evidence.items()
                    if k in ("source_id", "source", "source_date", "role_title", "role_level",
                             "geography", "employment_type", "currency", "period", "basis", "low", "high", "source_type")}
        result = evaluate_compensation(evidence, dict(self.context, employment="Contract"), today=date(2026, 12, 15))
        self.assertIsNone(result["range"])

    def test_adecco_table_is_reference_only(self):
        result = evaluate_compensation(None, dict(self.context, role="Machine Learning Engineer"),
                                       today=date(2026, 12, 15))
        self.assertIsNone(result["range"])
        self.assertEqual(len(result["published_reference_evidence"]), 1)
        self.assertIn("period", result["published_reference_evidence"][0]["limitations"].lower())

    def test_seniority_and_experience_are_separate(self):
        context = dict(self.context, level="Early career", experience_range="2–4 years")
        result = evaluate_compensation(None, context, today=date(2026, 12, 15))
        self.assertEqual(result["range"], [2200000, 3800000])
        self.assertIsNone(evaluate_compensation(None, dict(context, experience_range="6–10 years"),
                                                today=date(2026, 12, 15))["range"])
