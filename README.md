# HireBrief — Thinkbridge AI Hiring Intelligence take-home (Assignment 1)

HireBrief is a recruiter decision-support prototype. A vague hiring request goes in; a
validated hiring plan comes out. It asks clarifying questions, flags contradictions and
prohibited criteria, classifies the role track, assembles a six-section hiring report, and
attaches provenance to every claim. Human review stays mandatory throughout: the tool
produces a draft, never a decision.

Python 3.10+, standard library only, no runtime dependencies.

## How to run

```bash
python -m unittest discover -v      # 77 tests
python app.py                       # http://127.0.0.1:8765
```

In the browser, pick **Offline fixture — no model call**, load the example request, validate
it, then generate. The server binds to loopback only and holds sessions in memory for fifteen
minutes.

`python generate_samples.py` regenerates the offline exports (including the museum-conservator
custom role) against an ephemeral loopback server.

## Verification results

- **77 tests pass.** Re-run for this repository on 22 December 2026, Python 3.10.12, Linux.
- **Statement coverage 87.7%, branch coverage 78.9%, combined 85.2%** across the four Python
  application modules. Recorded 15 December 2026 with coverage.py and branch measurement. The
  coverage numbers are the author's recorded run; this repository's re-check re-ran the tests
  but not coverage.py, which is an optional development tool and not installed here.
- Browser checks, screenshots at five viewport widths (1440, 1280, 1024, 768, 390), the
  eight-page PDF export, and the security review are described in
  [VERIFICATION.md](VERIFICATION.md) and [TRACEABILITY.md](TRACEABILITY.md).

## Deliberately not implemented

- **No live model call.** Thinkbridge's Azure AI resource rejected key-based authentication
  (`AuthenticationTypeDisabled`), so SystemOne inference was never executed. The live path
  exists and is tested against mocked responses only. Nothing here claims a working live
  integration.
- No user authentication, no persistence, no database, no candidate records. Sessions live in
  memory and disappear on restart.
- No live market, salary or sourcing feeds. Compensation matching is limited to a small
  reviewed dataset and abstains outside it.
- No submission, publication or deployment path.
- Fairness and protected-criteria checks are heuristic and incomplete, and the accessibility
  work is not WCAG-certified.

## Layout

| Path | What it is |
| --- | --- |
| `app.py` | Loopback HTTP server, sessions, request validation |
| `engine.py` | Decision validation, clarification review, report assembly |
| `compensation.py` | Conservative compensation evidence matching |
| `app.js`, `app.css`, `index.html` | Browser client |
| `verify_foundry.py` | Preflight and opt-in inference verification |
| `test_*.py` | 77 unit and behaviour tests |
| `HireBrief_offline_report.pdf`, `hirebrief-report-390/768/1024/1280/1440.png`, `HireBrief_evidence_example.json` | Report PDF, five screenshots and the evidence example, at the repository root |
| `PROJECT_README.md` | The project's own README, unchanged apart from one added line |

## Changes made to publish this repository

1. **The assignment's Azure endpoint was removed from `engine.py`.** Line 160 previously
   hardcoded the assessment resource hostname and its project path. It now reads
   `HIRING_ENDPOINT` from the environment, with an unreachable `.invalid` placeholder default.
   No key, token or credential was ever in the source: the code reads `HIRING_API_KEY` or
   `HIRING_BEARER_TOKEN` plus `HIRING_MODEL` from the environment. Live runs now need
   `HIRING_ENDPOINT` set as well.
2. The project's own README was renamed to `PROJECT_README.md` so this file can serve as the
   entry point, and one line documenting `HIRING_ENDPOINT` was added to its Foundry section.
3. `RELEASE_MANIFEST.json` was regenerated for the file set in this repository after those
   edits, so its hashes match what is here.
4. GitHub's web uploader cannot keep a subfolder, so the seven files that sit under
   `artifacts/` in the submitted zip are at the repository root here. Nothing else moved.

Everything else is the work as it stood on 15 December 2026.
