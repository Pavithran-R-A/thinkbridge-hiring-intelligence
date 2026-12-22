"""Regenerate synthetic offline exports through the local server."""

from contextlib import contextmanager
from http.server import ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from urllib.request import Request, urlopen
import json

from app import Handler


REQUEST = "We need an AI engineer to help us build agent workflows."
BASE = {
    "outcome": "Reduce support triage time by 20%",
    "scope": "Integrate support APIs with human approval",
    "seniority": "Junior", "employment": "Full-time", "location": "India",
    "skills": "Must-have: Python, REST APIs; trainable: Kubernetes",
    "budget": "", "timeline": "Within 90 days",
}
EXAMPLES = (
    ("sample_output.json", "ai", BASE, None, None),
    ("custom_sample_output.json", "custom", BASE | {
        "outcome": "Stabilize paper archives and document condition",
        "scope": "Assess and stabilize paper collections", "seniority": "Independent specialist",
        "skills": "Must-have: Paper conservation, microscopy; trainable: Digital cataloging",
    }, {
        "title": "Museum Collections Conservator", "industry": "Museums",
        "responsibilities": "Assess and stabilize paper archives",
        "must_have_skills": "Paper conservation, microscopy",
        "preferred_skills": "Digital cataloging", "adjacent_titles": "Paper Conservator",
    }, None),
    ("compensation_example.json", "custom", BASE | {"seniority": "Early career"}, {
        "title": "AI Engineer (production)", "industry": "Support software",
        "responsibilities": "Integrate support APIs with human approval",
        "must_have_skills": "Python, REST APIs", "preferred_skills": "Kubernetes",
        "adjacent_titles": "AI Application Engineer",
        "experience_range": "2–4 years",
    }, {"currency": "INR", "period": "annual", "basis": "total compensation"}),
)


@contextmanager
def local_server():
    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}"
        finally:
            server.shutdown()
            worker.join()


def post(base, path, payload):
    request = Request(base + path, data=json.dumps(payload).encode(),
                      headers={"Content-Type": "application/json"}, method="POST")
    with urlopen(request, timeout=10) as response:
        return json.load(response)


def generate(base, example):
    filename, track, answers, custom, target = example
    analysis = post(base, "/analyze", {"request": REQUEST, "mode": "sample"})
    payload = {"analysis_id": analysis["analysis_id"], "request": REQUEST,
               "answers": answers, "track": track, "custom_role": custom}
    review = post(base, "/review", payload)
    payload |= {"acknowledged_unknowns": [k for k, v in answers.items() if not v],
                "acknowledged_issues": [i["id"] for i in review["issues"]],
                "compensation_target": target}
    return filename, post(base, "/report", payload)


if __name__ == "__main__":
    with local_server() as base:
        for example in EXAMPLES:
            filename, report = generate(base, example)
            (Path(__file__).parent / filename).write_text(
                json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            print(f"Generated offline {filename}")
