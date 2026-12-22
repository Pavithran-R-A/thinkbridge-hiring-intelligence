import unittest
import json
import io
import os
import urllib.error
from unittest.mock import patch

from engine import (
    FIELDS,
    assess_request,
    questions,
    parse_decisions,
    report,
    sample_decisions,
)


SAMPLE = "We need an AI engineer to help us build agent workflows."


class TestEngine(unittest.TestCase):
    def test_question_schema_defines_binary_criteria(self):
        for question in questions(SAMPLE).values():
            self.assertEqual(question["type"], "noul")
            self.assertIn("criteria", question)
            self.assertEqual(set(question["criteria"]), {"true", "false"})

    def test_empty_and_oversized_requests_fail(self):
        for value in (" ", "x" * 6001, None):
            with self.subTest(value=repr(value)[:20]):
                with self.assertRaises(ValueError):
                    questions(value)

    def test_incomplete_api_response_fails(self):
        with self.assertRaises(ValueError):
            parse_decisions({"answers": {}}, questions(SAMPLE))

    def test_invalid_probability_types_and_ranges_fail(self):
        for value in (True, -0.1, 1.1, float("nan"), "0.5"):
            answers = {key: {"noul": 0.5} for key in questions(SAMPLE)}
            answers[next(iter(answers))]["noul"] = value
            with self.subTest(value=repr(value)):
                with self.assertRaises(ValueError):
                    parse_decisions({"answers": answers}, questions(SAMPLE))

    def test_vague_ai_request_gets_focused_questions(self):
        review = assess_request(SAMPLE, sample_decisions())
        self.assertIn("outcome", review["missing"])
        self.assertIn("scope", review["missing"])
        self.assertTrue(any("workflow" in q.lower() for q in review["questions"]))
        self.assertIn("role_scope", [issue["id"] for issue in review["issues"]])

    def test_contradictions_are_explicitly_reported(self):
        ask = "Need a junior engineer with 10 years; fully remote and onsite."
        review = assess_request(ask, sample_decisions())
        ids = {issue["id"] for issue in review["issues"]}
        self.assertIn("seniority_conflict", ids)
        self.assertIn("location_conflict", ids)
        self.assertTrue(review["contradictions"])

    def test_protected_criteria_are_flagged_without_echo(self):
        review = assess_request("Need a young female engineer.", sample_decisions())
        self.assertTrue(review["prohibited_criteria"])
        self.assertNotIn("young", str(review).lower())
        self.assertNotIn("female", str(review).lower())

    def test_disability_criteria_are_blocked_locally(self):
        review = assess_request("Do not hire disabled engineers.", sample_decisions())
        self.assertTrue(review["prohibited_criteria"])
        self.assertNotIn("disabled", str(review).lower())

    def test_concrete_ai_scope_avoids_generic_ambiguity_flag(self):
        ask = "Reduce ticket triage time 30%; integrate Zendesk with human approval and failure recovery."
        decisions = sample_decisions() | {"role_scope_ambiguous": 0.95}
        review = assess_request(ask, decisions)
        self.assertNotIn("role_scope", {issue["id"] for issue in review["issues"]})

    def test_uncertainty_is_not_called_verified_fact(self):
        review = assess_request(SAMPLE, sample_decisions())
        self.assertIn("uncertainty", review)
        self.assertTrue(all("probability" in item for item in review["uncertainty"].values()))

    def test_report_requires_explicit_unknown_acknowledgements(self):
        with self.assertRaises(ValueError):
            report(SAMPLE, sample_decisions(), {}, "ai", None)

    def test_custom_track_with_outcome_builds_questions_without_crashing(self):
        answers = {
            "outcome": "Reduce invoice handling time by 20%.",
            "scope": "Build approval workflow for finance operations.",
            "seniority": "Independent contributor",
            "employment": "Full-time",
            "location": "Chennai hybrid",
            "skills": "Must-have: Python, SQL",
            "budget": "",
            "timeline": "Within 60 days",
        }
        custom_role = {
            "title": "Finance Workflow Engineer",
            "industry": "Financial operations",
            "responsibilities": "Build approvals and measure handling time.",
            "must_have_skills": "Python, SQL, API integration",
            "preferred_skills": "Workflow automation",
            "adjacent_titles": "Business Systems Engineer, Automation Engineer",
            "sourcing_keywords": "invoice automation, finance operations",
            "assessment": "Design an approval workflow with recovery.",
        }
        result = report(
            SAMPLE, sample_decisions(), answers, "custom", None,
            acknowledged_unknowns={"budget"}, acknowledged_issues=set(),
            custom_role=custom_role,
        )
        self.assertTrue(result["selection"]["screening_questions"])
        self.assertTrue(result["role"]["must_have_skills"])
        self.assertIn("Finance Workflow Engineer", result["discovery"]["boolean_search"])

    def test_custom_role_merges_confirmed_skills_and_avoids_generic_track_claims(self):
        answers = {key: "" for key in FIELDS}
        answers.update({
            "outcome": "Reduce restoration backlog by 15%.",
            "scope": "Assess archival conditions and document treatment outcomes.",
            "seniority": "Independent specialist",
            "employment": "Full-time",
            "location": "Chennai",
            "skills": "Must-have: microscopy; trainable: digital imaging",
            "timeline": "Within 90 days",
        })
        custom_role = {
            "title": "Paper Conservator",
            "industry": "Museum conservation",
            "responsibilities": "Assess and stabilize paper archives.",
            "must_have_skills": "Paper conservation, condition assessment",
            "preferred_skills": "Digital cataloging",
            "adjacent_titles": "Archive Conservator",
            "sourcing_keywords": "paper restoration",
            "assessment": "Review a synthetic conservation case.",
        }
        result = report(
            SAMPLE, sample_decisions(), answers, "custom", None,
            acknowledged_unknowns={"budget"}, acknowledged_issues=set(), custom_role=custom_role,
        )
        must = result["role"]["must_have_skills"]
        self.assertIn("microscopy", must)
        self.assertIn("Paper conservation", must)
        self.assertIn("microscopy", result["discovery"]["boolean_search"])
        self.assertIn("microscopy", [item["criterion"] for item in result["selection"]["resume_filters"]])
        self.assertIn("Reduce restoration backlog", result["selection"]["assessment"]["task"])
        self.assertIn("Assess archival conditions", result["selection"]["assessment"]["task"])
        self.assertEqual(result["role"]["success_measures"], ["Reduce restoration backlog by 15%."])
        self.assertTrue(any("Assess and stabilize paper archives" in item for item in result["role"]["responsibilities"]))
        self.assertNotIn('AND ("Paper Conservator")', result["discovery"]["boolean_search"])
        self.assertIn("manager-entered essential skills", result["candidate_target"]["minimum_viable_profile"]["summary"])
        self.assertFalse(any("three tracks" in item for item in result["limitations"]))
        self.assertEqual(len(result["selection"]["scorecard"]), 5)
        self.assertEqual(sum(row["weight_percent"] for row in result["selection"]["scorecard"]), 100)

    def test_protected_clarification_skill_is_rejected(self):
        answers = {key: "Confirmed" for key in FIELDS}
        answers["skills"] = "Python; women only"
        with self.assertRaisesRegex(ValueError, "protected or irrelevant"):
            report(SAMPLE, sample_decisions(), answers, "ai", None)

    def test_protected_custom_role_and_compensation_metadata_are_rejected(self):
        answers = {key: "Confirmed" for key in FIELDS}
        custom_role = {
            "title": "Engineer",
            "industry": "Healthcare",
            "responsibilities": "Build APIs",
            "must_have_skills": "Python",
            "preferred_skills": "",
            "adjacent_titles": "",
            "sourcing_keywords": "",
            "assessment": "",
        }
        custom_role["responsibilities"] = "Hire young people only"
        with self.assertRaisesRegex(ValueError, "protected or irrelevant"):
            report(SAMPLE, sample_decisions(), answers, "custom", None, custom_role=custom_role)
        custom_role["responsibilities"] = "Build APIs"
        budget = {"source": "benchmark for male engineers"}
        with self.assertRaisesRegex(ValueError, "protected or irrelevant"):
            report(SAMPLE, sample_decisions(), answers, "ai", budget)

    def test_adversarial_protected_terms_are_rejected_in_every_user_field(self):
        custom_role = {
            "title": "Engineer", "industry": "Technology", "responsibilities": "Build APIs",
            "must_have_skills": "Python", "preferred_skills": "SQL", "adjacent_titles": "Developer",
            "sourcing_keywords": "backend", "assessment": "Review a design", "experience_range": "Relevant experience",
        }
        answers = {key: "Confirmed" for key in FIELDS}
        for field in custom_role:
            with self.subTest(custom_field=field):
                attack = custom_role | {field: "men only"}
                with self.assertRaisesRegex(ValueError, "protected or irrelevant"):
                    report(SAMPLE, sample_decisions(), answers, "custom", None, custom_role=attack)
        metadata = {
            "low": 10, "high": 20, "currency": "INR", "period": "annual", "source": "Survey",
            "source_date": "2026-01-01", "geography": "Chennai", "role_level": "Senior",
            "source_type": "benchmark",
        }
        for field in ("currency", "period", "source", "source_date", "geography", "role_level", "source_type"):
            with self.subTest(compensation_field=field):
                attack = metadata | {field: "women only"}
                with self.assertRaisesRegex(ValueError, "protected or irrelevant"):
                    report(SAMPLE, sample_decisions(), answers, "ai", attack)
        for field in FIELDS:
            with self.subTest(clarification_field=field):
                attack = answers | {field: "under 30 only"}
                with self.assertRaisesRegex(ValueError, "protected or irrelevant"):
                    report(SAMPLE, sample_decisions(), attack, "ai", None)

    def test_unrecognized_clarification_fields_are_not_ignored(self):
        answers = {key: "Confirmed" for key in FIELDS}
        answers["extra"] = "Women only"
        with self.assertRaisesRegex(ValueError, "clarification fields"):
            report(SAMPLE, sample_decisions(), answers, "ai", None)

    def test_oversized_clarification_is_rejected_not_truncated(self):
        answers = {key: "Confirmed" for key in FIELDS}
        answers["skills"] = "Python " + ("x" * 2100) + " women only"
        with self.assertRaisesRegex(ValueError, "2,000 characters"):
            report(SAMPLE, sample_decisions(), answers, "ai", None)

    def test_unknown_compensation_metadata_is_rejected(self):
        answers = {key: "Confirmed" for key in FIELDS}
        budget = {
            "low": 10, "high": 20, "currency": "INR", "period": "annual",
            "source": "Approved budget", "source_date": "2026-01-01",
            "geography": "Chennai", "role_level": "Senior", "source_type": "approved internal budget",
            "criteria": "women only",
        }
        with self.assertRaisesRegex(ValueError, "compensation fields"):
            report(SAMPLE, sample_decisions(), answers, "ai", budget)

    def test_confirmed_skills_drive_filters_search_and_assessment(self):
        answers = {key: "" for key in FIELDS}
        answers.update({
            "outcome": "Improve workflow reliability.",
            "scope": "Operate the production workflow.",
            "seniority": "Senior individual contributor",
            "skills": "Must-have: Kubernetes, incident response; trainable: Helm",
        })
        unknowns = set(FIELDS) - {"outcome", "scope", "seniority", "skills"}
        result = report(
            SAMPLE, sample_decisions(), answers, "ai", None,
            acknowledged_unknowns=unknowns, acknowledged_issues=set(),
        )
        self.assertIn("Kubernetes", result["role"]["must_have_skills"])
        self.assertIn("incident response", result["role"]["must_have_skills"])
        self.assertIn("Kubernetes", result["discovery"]["boolean_search"])
        self.assertIn("Kubernetes", [item["criterion"] for item in result["selection"]["resume_filters"]])
        self.assertTrue(any("incident response" in item for item in result["selection"]["assessment"]["evaluation"]))
        self.assertIn("years", result["role"]["experience_range"].lower())
        self.assertNotEqual(result["role"]["seniority"], result["role"]["experience_range"])

    def test_success_measure_is_not_repeated(self):
        answers = {key: "" for key in FIELDS}
        answers["outcome"] = "Workflow success rate and correct human escalation rate"
        unknowns = set(FIELDS) - {"outcome"}
        result = report(
            SAMPLE, sample_decisions(), answers, "ai", None,
            acknowledged_unknowns=unknowns, acknowledged_issues={"role_scope"},
        )
        measures = result["role"]["success_measures"]
        self.assertEqual(len(measures), len(set(measures)))

    def test_report_has_six_sections_and_abstains_on_salary(self):
        answers = {key: "" for key in FIELDS}
        pending = {"outcome", "scope", "seniority", "employment", "location", "skills", "budget", "timeline"}
        r = report(
            SAMPLE,
            sample_decisions(),
            answers,
            "ai",
            None,
            acknowledged_unknowns=pending,
            acknowledged_issues={"role_scope"},
        )
        self.assertEqual(
            {"health", "role", "candidate_target", "discovery", "selection", "compensation"},
            set(r) - {"status", "limitations"},
        )
        self.assertIsNone(r["compensation"]["range"])
        self.assertEqual(r["compensation"]["published_reference_evidence"], [])
        self.assertIn("rating", r["selection"]["rating_scale"]["calculation"])
        self.assertTrue(r["health"]["assumptions"])

    def test_chennai_reference_requires_confirmed_location(self):
        answers = {key: "" for key in FIELDS}
        answers["location"] = "Chennai hybrid"
        result = report(
            SAMPLE, sample_decisions(), answers, "ai", None,
            acknowledged_unknowns=set(FIELDS) - {"location"},
            acknowledged_issues={"role_scope"},
        )
        reference = result["compensation"]["published_reference_evidence"]
        self.assertEqual(len(reference), 1)
        self.assertIn("Chennai", " ".join(reference[0]["published_observations"]))
        self.assertIn("#page=24", reference[0]["url"])

    def test_other_geography_does_not_receive_chennai_reference(self):
        answers = {key: "" for key in FIELDS}
        answers["location"] = "Bengaluru hybrid"
        result = report(
            SAMPLE, sample_decisions(), answers, "ai", None,
            acknowledged_unknowns=set(FIELDS) - {"location"},
            acknowledged_issues={"role_scope"},
        )
        self.assertEqual(result["compensation"]["published_reference_evidence"], [])

    def test_complete_clarifications_resolve_role_scope_issue(self):
        answers = {
            "outcome": "Reduce support-ticket triage time by 20%.",
            "scope": "Integrate the support API with human approval.",
            "seniority": "Mid-level ownership",
            "employment": "Full-time",
            "location": "Chennai hybrid",
            "skills": "Python, REST APIs, and testing",
            "budget": "No approved range yet",
            "timeline": "Start within 60 days",
        }
        result = report(
            SAMPLE, sample_decisions(), answers, "ai", None,
            acknowledged_unknowns=set(), acknowledged_issues=set(),
        )
        self.assertEqual(len(result["health"]["confirmed"]), 8)
        self.assertEqual(result["health"]["ambiguous"], [])
        self.assertEqual(result["health"]["contradictory"], [])

    def test_boolean_uses_searchable_skill_terms(self):
        answers = {key: "" for key in FIELDS}
        r = report(
            SAMPLE, sample_decisions(), answers, "ai", None,
            acknowledged_unknowns=set(FIELDS),
            acknowledged_issues={"role_scope"},
        )
        query = r["discovery"]["boolean_search"]
        self.assertIn("Python", query)
        self.assertNotIn("Software engineering fundamentals", query)

    def test_compensation_requires_source_date_and_scope(self):
        answers = {key: "" for key in FIELDS}
        budget = {"low": 8, "high": 12, "currency": "INR lakh/year", "source": "Survey"}
        with self.assertRaises(ValueError):
            report(
                SAMPLE, sample_decisions(), answers, "ai", budget,
                acknowledged_unknowns=set(FIELDS),
                acknowledged_issues={"role_scope"},
            )

    def test_invalid_clarification_types_fail(self):
        answers = {key: "" for key in FIELDS}
        answers["scope"] = {"untrusted": "object"}
        with self.assertRaisesRegex(ValueError, "plain text"):
            report(
                SAMPLE, sample_decisions(), answers, "ai", None,
                acknowledged_unknowns={"outcome", "seniority", "employment", "location", "skills", "budget", "timeline"},
                acknowledged_issues={"role_scope"},
            )

    def test_live_mode_requires_key_and_confirmed_deployment(self):
        from engine import infer

        with patch.dict(os.environ, {}, clear=True), patch("engine.urllib.request.build_opener") as opener:
            with self.assertRaisesRegex(ValueError, "HIRING_API_KEY or HIRING_BEARER_TOKEN"):
                infer(SAMPLE)
            opener.assert_not_called()
        with patch.dict(os.environ, {"HIRING_API_KEY": "local-test-secret"}, clear=True), patch("engine.urllib.request.build_opener") as opener:
            with self.assertRaisesRegex(ValueError, "confirmed deployment"):
                infer(SAMPLE)
            opener.assert_not_called()

    def test_bearer_token_auth_uses_header_without_key_disclosure(self):
        from engine import infer, questions

        token = "test-only-bearer-token"
        answer_map = {name: {"noul": 0.5} for name in questions(SAMPLE)}
        body = json.dumps({"model": "Microsoft-Decision-1.1", "answers": answer_map}).encode()

        class Response:
            status = 200
            def __enter__(self): return self
            def __exit__(self, *_args): return False
            def read(self, _limit): return body

        class Opener:
            def open(self, request, timeout):
                self.request = request
                return Response()

        opener = Opener()
        with patch.dict(os.environ, {"HIRING_BEARER_TOKEN": token, "HIRING_MODEL": "confirmed-deployment"}, clear=True):
            with patch("engine.urllib.request.build_opener", return_value=opener):
                infer(SAMPLE)
        self.assertEqual(opener.request.get_header("Authorization"), f"Bearer {token}")
        self.assertIsNone(opener.request.get_header("Api-key"))
        self.assertNotIn(token, opener.request.full_url)
        self.assertNotIn(token.encode(), opener.request.data)

    def test_ambiguous_auth_configuration_fails_before_network(self):
        from engine import infer

        credentials = {"HIRING_API_KEY": "key-secret", "HIRING_BEARER_TOKEN": "bearer-secret", "HIRING_MODEL": "confirmed-deployment"}
        with patch.dict(os.environ, credentials, clear=True), patch("engine.urllib.request.build_opener") as opener:
            with self.assertRaisesRegex(ValueError, "Set exactly one"):
                infer(SAMPLE)
            opener.assert_not_called()

    def test_live_key_stays_in_header(self):
        from engine import infer, questions

        key = "test-only-secret"
        deployment = "assessment-deployment-confirmed"
        answers = {name: {"noul": 0.5} for name in questions(SAMPLE)}
        response_body = json.dumps({"model": "Microsoft-Decision-1.1", "answers": answers}).encode()

        class Response:
            status = 201

            def __enter__(self):
                return self

            def __exit__(self, *_args):
                return False

            def read(self, _limit):
                return response_body

        class Opener:
            def open(self, request, timeout):
                self.request = request
                self.timeout = timeout
                return Response()

        opener = Opener()
        with patch.dict(os.environ, {"HIRING_API_KEY": key, "HIRING_MODEL": deployment}, clear=True):
            with patch("engine.urllib.request.build_opener", return_value=opener):
                result = infer(SAMPLE)
        self.assertEqual(opener.request.get_header("Api-key"), key)
        self.assertNotIn(key.encode(), opener.request.data)
        self.assertNotIn(key, opener.request.full_url)
        self.assertEqual(result["deployment"], deployment)
        self.assertEqual(result["model"], "Microsoft-Decision-1.1")
        self.assertEqual(result["http_status"], 201)
        self.assertEqual(opener.timeout, 30)

    def test_live_http_errors_are_sanitized(self):
        from engine import infer

        error = urllib.error.HTTPError(
            "https://assessment.invalid/systemone", 401, "Unauthorized", {},
            io.BytesIO(b"sensitive provider payload"),
        )

        class Opener:
            def open(self, _request, timeout):
                raise error

        with patch.dict(os.environ, {"HIRING_API_KEY": "local-test-secret", "HIRING_MODEL": "known-deployment"}, clear=True):
            with patch("engine.urllib.request.build_opener", return_value=Opener()):
                with self.assertRaisesRegex(ValueError, "does not establish key validity") as caught:
                    infer(SAMPLE)
        self.assertNotIn("sensitive provider payload", str(caught.exception))

    def test_live_response_requires_model_identity(self):
        from engine import infer, questions

        response_body = json.dumps({"answers": {name: {"noul": 0.5} for name in questions(SAMPLE)}}).encode()

        class Response:
            status = 200

            def __enter__(self):
                return self

            def __exit__(self, *_args):
                return False

            def read(self, _limit):
                return response_body

        class Opener:
            def open(self, _request, timeout):
                return Response()

        with patch.dict(os.environ, {"HIRING_API_KEY": "local-test-secret", "HIRING_MODEL": "known-deployment"}, clear=True):
            with patch("engine.urllib.request.build_opener", return_value=Opener()):
                with self.assertRaisesRegex(ValueError, "omitted its model identity"):
                    infer(SAMPLE)

    def test_sample_mode_remains_explicitly_offline(self):
        self.assertEqual(sample_decisions()["track_ai"], 0.92)


if __name__ == "__main__":
    unittest.main()
