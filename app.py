"""Loopback-only web application for the HireBrief prototype."""

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse
from collections import OrderedDict
from copy import deepcopy
import json
import os
import secrets
import threading
import time

from engine import FIELDS, TRACKS, PROTECTED_PATTERN, assess_request, infer, questions, report, review_clarifications, sample_decisions


ROOT = Path(__file__).parent
MAX_REQUEST_BYTES = 100_000
STATIC_FILES = {
    "/app.css": ("app.css", "text/css"),
    "/app.js": ("app.js", "text/javascript"),
    "/favicon.svg": ("favicon.svg", "image/svg+xml"),
}


def inference_configured(environ=None):
    values = os.environ if environ is None else environ
    credentials = (bool(values.get("HIRING_API_KEY")), bool(values.get("HIRING_BEARER_TOKEN")))
    return sum(credentials) == 1 and bool(values.get("HIRING_MODEL"))


class AnalysisSessionStore:
    """Bounded, process-local authority for validated analysis results."""

    def __init__(self, ttl_seconds=900, max_entries=128, clock=time.monotonic):
        self.ttl_seconds = ttl_seconds
        self.max_entries = max_entries
        self.clock = clock
        self._items = OrderedDict()
        self._lock = threading.RLock()

    def _prune(self, now):
        expired = [key for key, value in self._items.items() if now - value["created"] >= self.ttl_seconds]
        for key in expired:
            self._items.pop(key, None)

    def create(self, request, analysis):
        now = self.clock()
        with self._lock:
            self._prune(now)
            while len(self._items) >= self.max_entries:
                self._items.popitem(last=False)
            session_id = secrets.token_urlsafe(32)
            self._items[session_id] = {
                "created": now,
                "request": request,
                "analysis": deepcopy(analysis),
            }
            return session_id

    def get(self, session_id):
        now = self.clock()
        if not isinstance(session_id, str) or not 40 <= len(session_id) <= 64:
            raise ValueError("Analysis is missing or expired. Validate again.")
        with self._lock:
            self._prune(now)
            value = self._items.get(session_id)
            if value is None:
                raise ValueError("Analysis is missing or expired. Validate again.")
            self._items.move_to_end(session_id)
            return deepcopy(value)


ANALYSIS_SESSIONS = AnalysisSessionStore()


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        # Hiring requests and credentials never enter HTTP access logs.
        pass

    def reply(self, status, body, content_type="application/json"):
        self.send_response(status)
        self.send_header("Content-Type", f"{content_type}; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; "
            "img-src 'self' data:; base-uri 'none'; frame-ancestors 'none'; form-action 'self'",
        )
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def json(self, status, body):
        encoded = json.dumps(body, ensure_ascii=False, allow_nan=False).encode("utf-8")
        self.reply(status, encoded)

    def do_GET(self):
        if self.path == "/":
            return self.reply(200, (ROOT / "index.html").read_bytes(), "text/html")
        if self.path in STATIC_FILES:
            filename, content_type = STATIC_FILES[self.path]
            return self.reply(200, (ROOT / filename).read_bytes(), content_type)
        if self.path == "/config":
            return self.json(
                200,
                {
                    "fields": FIELDS,
                    "tracks": {key: value["title"] for key, value in TRACKS.items()},
                    "configured": inference_configured(),
                },
            )
        return self.json(404, {"error": "Not found"})

    def _origin_allowed(self):
        origin = self.headers.get("Origin")
        if origin is None:
            return True
        parsed = urlparse(origin)
        host = self.headers.get("Host", "")
        return parsed.scheme == "http" and parsed.hostname in {"127.0.0.1", "localhost"} and parsed.netloc == host

    def do_POST(self):
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= MAX_REQUEST_BYTES:
                raise ValueError("Invalid request size.")
            self.connection.settimeout(5)
            raw = self.rfile.read(length)
            if len(raw) != length:
                raise ValueError("Incomplete request body.")
            if not self._origin_allowed() or self.headers.get("Content-Type", "").split(";")[0] != "application/json":
                return self.json(403, {"error": "Local JSON requests only."})
            payload = json.loads(raw.decode("utf-8"))
            if not isinstance(payload, dict):
                raise ValueError("Invalid request fields.")
            request = payload.get("request")
            questions(request)
            if PROTECTED_PATTERN.search(request):
                raise ValueError("Remove potentially protected or irrelevant personal criteria before continuing.")

            if self.path == "/analyze":
                if set(payload) - {"request", "mode"}:
                    raise ValueError("Unexpected analysis fields.")
                mode = payload.get("mode")
                if mode == "sample":
                    if request.strip() != "We need an AI engineer to help us build agent workflows.":
                        raise ValueError("The offline fixture only supports the provided example.")
                    result = {
                        "decisions": sample_decisions(),
                        "model": "Offline fixture — no model called",
                        "deployment": None,
                        "mode": "sample",
                    }
                elif mode == "live":
                    result = infer(request)
                else:
                    raise ValueError("Select live or offline fixture mode.")
                result["review"] = assess_request(request, result["decisions"])
                if result["review"]["prohibited_criteria"]:
                    raise ValueError("Remove potentially protected or irrelevant personal criteria before continuing.")
                session_id = ANALYSIS_SESSIONS.create(request, result)
                return self.json(200, result | {"analysis_id": session_id})

            if self.path in ("/report", "/review"):
                allowed = {
                    "analysis_id", "request", "answers", "track", "custom_role", "budget",
                    "acknowledged_unknowns", "acknowledged_issues", "compensation_target",
                }
                if set(payload) - allowed or "decisions" in payload:
                    raise ValueError("Report accepts server-issued analysis data only.")
                analysis_id = payload.get("analysis_id")
                session = ANALYSIS_SESSIONS.get(analysis_id)
                if payload.get("request") != session["request"]:
                    raise ValueError("Request does not match its validated analysis.")
                if self.path == "/review":
                    review = review_clarifications(session["request"], session["analysis"]["decisions"],
                                                   payload.get("answers"), payload.get("track"), payload.get("custom_role"))
                    return self.json(200, review)
                required_lists = ("acknowledged_unknowns", "acknowledged_issues")
                for name in required_lists:
                    values = payload.get(name)
                    if not isinstance(values, list) or not all(isinstance(item, str) for item in values):
                        raise ValueError("Review all unanswered fields and detected issues.")
                result = report(
                    session["request"],
                    session["analysis"]["decisions"],
                    payload.get("answers"),
                    payload.get("track"),
                    payload.get("budget"),
                    acknowledged_unknowns=set(payload["acknowledged_unknowns"]),
                    acknowledged_issues=set(payload["acknowledged_issues"]),
                    custom_role=payload.get("custom_role"),
                    compensation_target=payload.get("compensation_target"),
                )
                analysis = session["analysis"]
                provenance = {key: deepcopy(analysis.get(key)) for key in
                              ("mode", "model", "deployment", "http_status", "decisions", "review")}
                provenance["request"] = session["request"]
                provenance["description"] = "Original analysis signals. Clarified facts appear in the report."
                return self.json(200, {"provenance": provenance, "report": result})

            return self.json(404, {"error": "Not found"})
        except (ValueError, KeyError, TypeError, UnicodeDecodeError, json.JSONDecodeError) as error:
            message = str(error) if isinstance(error, ValueError) else "Invalid request fields."
            return self.json(400, {"error": message})
        except Exception:
            return self.json(500, {"error": "Unexpected local application failure."})


if __name__ == "__main__":
    print("HireBrief local prototype: http://127.0.0.1:8765 — Ctrl+C to stop", flush=True)
    ThreadingHTTPServer(("127.0.0.1", 8765), Handler).serve_forever()
