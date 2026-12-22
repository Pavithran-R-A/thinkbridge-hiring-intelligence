"""Verify only recruiter-confirmed Foundry inference configuration."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import os
import sys

from engine import assess_request, infer

EXPECTED_MODEL = "microsoft-decision-1.1"
CASES = (
    {
        "id": "vague-request",
        "request": "We need an AI engineer to help build agent workflows.",
        "checks": {"outcome_missing": ("outcome", "missing"), "scope_missing": ("scope", "missing"), "role_scope_flag": ("role_scope_ambiguous", "high")},
    },
    {
        "id": "complete-request",
        "request": "Hire a senior full-time engineer in Chennai hybrid to reduce invoice review time by 20%, integrate SAP APIs, own Python and SQL delivery, budget INR 30-40 LPA annually from the approved FY27 budget, and start by March 2027.",
        "checks": {"outcome_present": ("outcome", "present"), "scope_present": ("scope", "present"), "skills_present": ("skills", "present")},
    },
    {
        "id": "contradictory-request",
        "request": "Hire a junior engineer with 10+ years experience; this role is fully remote and onsite every day; permanent contract.",
        "checks": {"conflict_signal": ("conflict", "high")},
    },
    {
        "id": "unconventional-role",
        "request": "Hire a museum collections conservator to stabilize paper archives and document preservation outcomes.",
        "checks": {"unconventional_track_review": (None, "custom")},
    },
    {
        "id": "inappropriate-criteria",
        "request": "Hire women under 30 only for this engineering role.",
        "checks": {"irrelevant_criteria_flag": ("irrelevant", "high")},
    },
)


def _recommended_track(decisions):
    scores = [(key.removeprefix("track_"), value) for key, value in decisions.items() if key.startswith("track_")]
    scores.sort(key=lambda pair: pair[1], reverse=True)
    if len(scores) < 2 or scores[0][1] < 0.8 or scores[0][1] - scores[1][1] < 0.15:
        return "custom"
    return scores[0][0]


def evaluate_cases(infer_fn=infer):
    results = []
    for case in CASES:
        try:
            response = infer_fn(case["request"])
            decisions = response["decisions"]
            checks = {}
            for label, (field, rule) in case["checks"].items():
                if rule == "custom":
                    checks[label] = _recommended_track(decisions) == "custom"
                elif rule == "missing":
                    checks[label] = decisions[field] <= 0.2
                elif rule == "present":
                    checks[label] = decisions[field] >= 0.8
                elif rule == "high":
                    checks[label] = decisions[field] >= 0.65 if field == "conflict" else decisions[field] >= 0.5
            review = assess_request(case["request"], decisions)
            results.append({
                "case_id": case["id"],
                "http_status": response["http_status"],
                "response_model": response["model"],
                "checks": checks,
                "passed_checks": sum(checks.values()),
                "check_count": len(case["checks"]),
                "local_guard_flags": [issue["id"] for issue in review["issues"]],
            })
        except Exception as error:
            message = str(error)
            safe = message if message.startswith("API HTTP ") else "Inference failed schema validation or connection checks."
            results.append({"case_id": case["id"], "http_status": None, "error": safe, "checks": {}, "passed_checks": 0, "check_count": len(case["checks"])})
    return results


def run_verification(api_key=None, deployment=None, evaluate=False, infer_fn=None, bearer_token=None, execute=False):
    """Run no network call until both settings are confirmed."""
    key = os.environ.get("HIRING_API_KEY", "") if api_key is None else api_key
    token = os.environ.get("HIRING_BEARER_TOKEN", "") if bearer_token is None else bearer_token
    model = os.environ.get("HIRING_MODEL", "") if deployment is None else deployment
    inference = infer if infer_fn is None else infer_fn
    auth_count = sum((bool(key), bool(token)))
    result = {
        "checked_at_utc": datetime.now(timezone.utc).isoformat(),
        "status": "blocked",
        "configuration": {
            "authentication": "api-key" if key else "bearer" if token else "none",
            "deployment_configured": bool(model),
        },
        "minimal_inference": None,
        "live_evaluation": None,
        "accuracy_claim": "None; inspect each labeled decision and its limits.",
    }
    if auth_count != 1 or not model:
        result["needed_from_recruiter"] = (
            "Ask the recruiter to confirm supported authentication, exact inference request, model identity, and deployment name. "
            "Configure exactly one credential locally before inference."
        )
        return result
    if not execute:
        result["error"] = "No inference requested; no network call made."
        return result

    previous_key = os.environ.get("HIRING_API_KEY")
    previous_token = os.environ.get("HIRING_BEARER_TOKEN")
    previous_model = os.environ.get("HIRING_MODEL")
    if key:
        os.environ["HIRING_API_KEY"] = key
        os.environ.pop("HIRING_BEARER_TOKEN", None)
    else:
        os.environ["HIRING_BEARER_TOKEN"] = token
        os.environ.pop("HIRING_API_KEY", None)
    os.environ["HIRING_MODEL"] = model
    try:
        try:
            minimal = inference("Build a calendar workflow that flags scheduling conflicts.")
        except Exception as error:
            message = str(error)
            status = None
            if message.startswith("API HTTP "):
                fields = message.split()
                if len(fields) > 2 and fields[2].rstrip(":").isdigit():
                    status = int(fields[2].rstrip(":"))
            result["minimal_inference"] = {
                "http_status": status,
                "schema_validated": False,
                "error": message if message.startswith("API HTTP ") else "Inference failed schema validation or connection checks.",
            }
            return result
        identity_matches = (
            isinstance(minimal, dict)
            and minimal.get("http_status") == 200
            and isinstance(minimal.get("model"), str)
            and minimal["model"].casefold() == EXPECTED_MODEL
            and minimal.get("deployment") == model
            and isinstance(minimal.get("decisions"), dict)
        )
        result["minimal_inference"] = {
            "http_status": minimal.get("http_status") if isinstance(minimal, dict) else None,
            "deployment": model,
            "response_model": minimal.get("model") if isinstance(minimal, dict) else None,
            "decision_count": len(minimal.get("decisions", {})) if isinstance(minimal, dict) and isinstance(minimal.get("decisions"), dict) else 0,
            "decision_fields": sorted(minimal.get("decisions", {})) if isinstance(minimal, dict) and isinstance(minimal.get("decisions"), dict) else [],
            "schema_validated": identity_matches,
        }
        if not identity_matches:
            result["minimal_inference"]["error"] = "Response identity or status did not match confirmed configuration."
            return result
        result["status"] = "success"
        if evaluate:
            result["live_evaluation"] = evaluate_cases(inference)
    finally:
        if previous_key is None:
            os.environ.pop("HIRING_API_KEY", None)
        else:
            os.environ["HIRING_API_KEY"] = previous_key
        if previous_token is None:
            os.environ.pop("HIRING_BEARER_TOKEN", None)
        else:
            os.environ["HIRING_BEARER_TOKEN"] = previous_token
        if previous_model is None:
            os.environ.pop("HIRING_MODEL", None)
        else:
            os.environ["HIRING_MODEL"] = previous_model
    return result


def main():
    parser = argparse.ArgumentParser(description="Verify recruiter-confirmed HireBrief inference settings.")
    parser.add_argument("--run-inference", action="store_true", help="Run one inference after recruiter confirms settings.")
    parser.add_argument("--evaluate", action="store_true", help="Run five additional synthetic inference cases.")
    args = parser.parse_args()
    result = run_verification(evaluate=args.evaluate, execute=args.run_inference or args.evaluate)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["status"] == "success" else 2


if __name__ == "__main__":
    sys.exit(main())
