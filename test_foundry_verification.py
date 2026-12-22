import unittest
from unittest.mock import patch

import verify_foundry
from engine import sample_decisions


class TestFoundryVerification(unittest.TestCase):
    def test_verifier_contains_no_speculative_discovery_helper(self):
        self.assertFalse(hasattr(verify_foundry, "discover"))
        self.assertFalse(hasattr(verify_foundry, "DISCOVERY_URL"))

    def test_missing_configuration_stops_without_network_or_inference(self):
        with patch("verify_foundry.infer") as infer:
            result = verify_foundry.run_verification("", "")
        self.assertEqual(result["status"], "blocked")
        self.assertIsNone(result["minimal_inference"])
        infer.assert_not_called()

    def test_unconfirmed_deployment_stops_without_inference(self):
        with patch("verify_foundry.infer") as infer:
            result = verify_foundry.run_verification("local-test-secret", "")
        self.assertEqual(result["status"], "blocked")
        self.assertIn("recruiter", result["needed_from_recruiter"].lower())
        self.assertNotIn("local-test-secret", str(result))
        infer.assert_not_called()

    def test_confirmed_deployment_runs_one_sanitized_inference(self):
        fake = {
            "http_status": 200,
            "model": "Microsoft-Decision-1.1",
            "deployment": "confirmed-assessment-deployment",
            "decisions": sample_decisions(),
        }
        with patch("verify_foundry.infer", return_value=fake) as infer:
            result = verify_foundry.run_verification("local-test-secret", "confirmed-assessment-deployment", execute=True)
        self.assertEqual(result["status"], "success")
        self.assertEqual(result["minimal_inference"]["http_status"], 200)
        self.assertEqual(result["minimal_inference"]["response_model"], "Microsoft-Decision-1.1")
        self.assertTrue(result["minimal_inference"]["schema_validated"])
        self.assertIsNone(result["live_evaluation"])
        self.assertNotIn("local-test-secret", str(result))
        infer.assert_called_once()

    def test_mismatched_model_identity_blocks_evaluation(self):
        fake = {
            "http_status": 200,
            "model": "Unknown-Model",
            "deployment": "confirmed-assessment-deployment",
            "decisions": sample_decisions(),
        }
        with patch("verify_foundry.infer", return_value=fake) as infer:
            result = verify_foundry.run_verification("local-test-secret", "confirmed-assessment-deployment", evaluate=True, execute=True)
        self.assertEqual(result["status"], "blocked")
        self.assertFalse(result["minimal_inference"]["schema_validated"])
        self.assertIsNone(result["live_evaluation"])
        infer.assert_called_once()

    def test_live_evaluation_requires_explicit_opt_in(self):
        minimal = {
            "http_status": 200,
            "model": "Microsoft-Decision-1.1",
            "deployment": "confirmed-assessment-deployment",
            "decisions": sample_decisions(),
        }
        fake = unittest.mock.Mock(return_value=minimal)
        with patch("verify_foundry.infer", fake):
            result = verify_foundry.run_verification("local-test-secret", "confirmed-assessment-deployment", evaluate=True, execute=True)
        self.assertEqual(len(result["live_evaluation"]), 5)
        self.assertEqual(fake.call_count, 6)

    def test_valid_environment_still_needs_explicit_inference_opt_in(self):
        with patch("verify_foundry.infer") as infer:
            result = verify_foundry.run_verification("local-test-secret", "confirmed-assessment-deployment")
        self.assertEqual(result["status"], "blocked")
        self.assertIn("no network call", result["error"].lower())
        infer.assert_not_called()


if __name__ == "__main__":
    unittest.main()
