"""Labeled local guardrail cases; not live model accuracy results."""

import json
from pathlib import Path
import unittest

from engine import assess_request, sample_decisions


CASES = json.loads((Path(__file__).parent / "evaluation_cases.json").read_text(encoding="utf-8"))


class TestLabeledReasoningCases(unittest.TestCase):
    def test_labeled_local_review_flags(self):
        for case in CASES:
            with self.subTest(case=case["id"]):
                review = assess_request(case["request"], sample_decisions())
                actual = {issue["id"] for issue in review["issues"]}
                self.assertEqual(actual, set(case["expected_flags"]))

    def test_custom_sample_has_complete_offline_report(self):
        fixture = json.loads((Path(__file__).parent / "custom_sample_output.json").read_text(encoding="utf-8"))
        self.assertEqual(fixture["provenance"]["mode"], "sample")
        self.assertEqual(fixture["report"]["role"]["title"], "Museum Collections Conservator")
        self.assertIn("microscopy", fixture["report"]["discovery"]["boolean_search"])
        self.assertEqual(len(fixture["report"]["selection"]["scorecard"]), 5)
        self.assertIsNone(fixture["report"]["compensation"]["range"])
        self.assertNotIn("analysis_id", str(fixture))

    def test_saved_example_is_clearly_offline(self):
        fixture = json.loads((Path(__file__).parent / "sample_output.json").read_text(encoding="utf-8"))
        self.assertEqual(fixture["provenance"]["mode"], "sample")
        self.assertIn("no model called", fixture["provenance"]["model"].lower())
        self.assertIsNone(fixture["report"]["compensation"]["range"])

    def test_reviewed_evidence_example_is_offline_and_scoped(self):
        fixture = json.loads((Path(__file__).parent / "compensation_example.json").read_text(encoding="utf-8"))
        self.assertEqual(fixture["provenance"]["mode"], "sample")
        evidence = fixture["report"]["compensation"]
        self.assertEqual(evidence["range_kind"], "directional market benchmark")
        self.assertEqual(evidence["evidence"]["source_id"], "instahyre-ai-early")
        self.assertIn("employment", evidence["limitations"].lower())


if __name__ == "__main__":
    unittest.main()
