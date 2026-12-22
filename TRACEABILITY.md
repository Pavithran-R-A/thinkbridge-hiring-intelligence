# Assignment 1 traceability

Authority is the supplied assessment brief.
Assignment 2 remains outside scope.
Evidence reviewed on 15 December 2026.
Local verification excludes live model inference.

| ID | Criterion | Implementation or evidence | Status |
|---|---|---|---|
| 01 | Natural-language request | `index.html`, `/analyze`, request tests | Local pass |
| 02 | Missing information | `assess_request`, labelled cases | Local pass |
| 03 | Ambiguous terms | `_rule_issues`, clarification tests | Heuristic |
| 04 | Competing priorities | Combined review, location and skill conflicts | Heuristic |
| 05 | Focused questions | `FIELDS`, issue questions, browser review | Local pass |
| 06 | Explicit assumptions | `health.unknown`, `assumptions` | Local pass |
| 07 | Title and level | Track or custom title, clarified seniority | Local pass |
| 08 | Employment and location | Role fields, conflict checks | Local pass |
| 09 | Business outcome | Clarified outcome, assessment scope | Local pass |
| 10 | Responsibilities and measures | Role section, duplicate regression | Local pass |
| 11 | Essential and preferred skills | `_skill_groups`, alignment tests | Local pass |
| 12 | Experience range | Template suggestions or custom input | Conditional |
| 13 | Ideal and minimum profiles | `candidate_target`, custom sample | Local pass |
| 14 | Adjacent titles and backgrounds | Role templates and custom fields | Local pass |
| 15 | Source companies and talent pools | Illustrative organizations and categories | Conditional |
| 16 | Boolean searches | Strict, broadened and domain searches | Local pass |
| 17 | LinkedIn and job-board searches | Discovery output and copy controls | Local pass |
| 18 | No invented candidate data | Strategy-only output, no candidate feed | Local pass |
| 19 | Resume filters and knockouts | Essential evidence checks, human decision boundary | Local pass |
| 20 | Targeted screening questions | Essential skill and outcome questions | Local pass |
| 21 | Structured interview scorecard | Five weighted dimensions, rating scale | Local pass |
| 22 | Practical assessment and red flags | Scope-aligned task, timeboxes, follow-ups | Local pass |
| 23 | Salary range and assumptions | Scoped Instahyre example, abstention | Conditional |
| 24 | Salary source and limitations | Research record, evidence metadata and factors | Conditional |
| 25 | Six report sections | `report`, browser six-module check | Local pass |
| 26 | Known, unknown, ambiguous, contradictory, assumed | `health` schema, review acknowledgements | Local pass |
| 27 | Facts versus inference | Server provenance, user-entered and template labels | Local pass |
| 28 | Missing evidence and uncertainty | Health signals, uncalibrated probability labels | Local pass |
| 29 | Protected traits excluded | Adversarial tests across fields | Heuristic |
| 30 | Human hiring decisions | Selection boundary, UI and exports | Local pass |
| 31 | Supplied API integration | Server-only auth headers, mocked transport tests | Live blocked |
| 32 | Official documentation | Microsoft Decision and authentication guidance | Reviewed |
| 33 | Confirmed deployment | Prior discovery returned 404 | Recruiter blocked |
| 34 | Model selection rationale | Decision 1.1 intended; deployment unconfirmed | Live blocked |
| 35 | Validated structured outputs | `parse_decisions`, malformed response tests | Local pass |
| 36 | Evidence and uncertainty guardrails | Typed questions, deterministic report, source labels | Local pass |
| 37 | Missing credentials and invalid responses | Mocked error and configuration tests | Local pass |
| 38 | Timeouts and missing details | Transport timeout, clarification tests | Local pass |
| 39 | Privacy and logging | Disabled access logs, memory-only sessions | Reviewed |
| 40 | Loading and readable interface | Browser workflow, status regions | Local pass |
| 41 | Offline mode | Fixed sample, sample restrictions | Local pass |
| 42 | Offline disclosure | UI, server provenance, sample exports | Local pass |
| 43 | Export | Downloaded JSON and saved PDF | Local pass |
| 44 | Accessibility | Labels, focus, keyboard navigation, responsive checks | Manual partial |
| 45 | Normal and adversarial tests | 77 automated tests, labelled local cases | Local pass |
| 46 | Live labelled model evaluation | Five-case harness, explicit opt-in | Recruiter blocked |
| 47 | Complete browser workflow | Custom role, conflict correction, export | Local pass |
| 48 | Console and network inspection | Browser run recorded zero errors | Local pass |
| 49 | Security and dependencies | Loopback, CSP, origin checks, standard library | Reviewed |
| 50 | Reproducible setup | README, sample generator | Local pass |
| 51 | Demo inputs and outputs | Three generated offline JSON examples | Local pass |
| 52 | Architecture and model rationale | Interview guide, README | Documented |
| 53 | Ten-minute demo | Interview guide | Documented |
| 54 | Limitations and next steps | README, interview guide | Documented |
| 55 | Interview questions | Interview guide question bank | Documented |
| 56 | Actual verification results | Results below | Documented |
| 57 | Custom roles | Museum example and regression tests | Local pass |
| 58 | Analysis integrity | Session expiry, mismatch and tampering tests | Local pass |
| 59 | Clarification fairness | Combined text and compensation checks | Heuristic |
| 60 | Authentication safeguards | Exactly one credential and confirmed deployment | Local pass |
| 61 | No speculative discovery | Explicit verifier opt-in, no fallback | Local pass |
| 62 | Evidence integrity | Date, scope, category and reviewed-record checks | Local pass |
| 63 | Skill priority propagation | Search, filters, questions and assessment tests | Local pass |
| 64 | Source research | Compensation research and reviewed records | Conditional |

## Rubric coverage

| Area | Weight | Evidence and limits |
|---|---:|---|
| Practical usefulness | 30% | Six modules, searches, scorecards, scoped compensation |
| Reasoning quality | 25% | Combined review, abstention, priority tests |
| Explainability | 20% | Evidence labels, server provenance, source caveats |
| Product flow | 15% | Browser workflow, keyboard checks, exports |
| Technical implementation | 10% | Typed validation and integration harness; live blocked |

## Release checklist

| Item | Evidence | Status |
|---|---|---|
| Working prototype | Offline application and browser verification | Local pass |
| Model name and rationale | Intended Decision 1.1, deployment unconfirmed | Live blocked |
| Demo inputs and outputs | Generated JSON examples and saved PDF | Local pass |
| Limitations and next steps | README and interview guide | Documented |
| Runnable source | Standard-library application and tests | Local pass |

## Verification record

- 77 unit and integration tests passed.
- Python compilation and JavaScript syntax passed.
- Browser completed conflict correction and generation.
- Six report modules rendered successfully.
- Widths tested were 1440, 1280, 1024, 768, 390.
- No horizontal overflow appeared at these widths.
- CSS zoom checks covered 125% and 200%.
- Keyboard navigation reached the next section link.
- Search copying succeeded.
- No console warnings or errors appeared.
- No failed requests or HTTP errors appeared.
- JSON download and PDF saving succeeded.
- Coverage results appear in `VERIFICATION.md`.
- Model evaluation remains unrun against the resource.

## Remaining gaps

- Recruiter must confirm authentication and deployment.
- Recruiter must confirm working request and response.
- Recruiter must authorize cost-free live testing.
- Live schema and model identity remain unverified.
- Fairness detection remains heuristic.
- Compensation coverage remains narrow.
- Independent accessibility certification remains outstanding.
- No public release or submission occurred.

