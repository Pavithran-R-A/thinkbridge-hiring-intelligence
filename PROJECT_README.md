# HireBrief — Assignment 1

Recruiter decision support for hiring intelligence.
Human review remains essential throughout.

## Start locally

Use Python 3.10 or newer.
Runtime dependencies use the standard library.

```powershell
python -m unittest discover -v
python app.py
```

Open [the local application](http://127.0.0.1:8765).
Select **Offline fixture — no model call**.
Load the example and validate it.
Choose a role track or custom role.
Complete the fields or acknowledge unknowns.
Review flagged issues before generating.
Download JSON or save through Print.

Offline analysis uses fixed synthetic signals.
It supports the supplied example request only.
Custom clarification fields remain editable.
No live inference occurs in offline mode.

## Architecture

```text
Browser → loopback HTTP server
        → input validation
        → offline fixture or confirmed inference
        → typed decision validation
        → bounded server analysis session
        → combined clarification review
        → deterministic report assembly
        → server-generated provenance and report
        → JSON download or print
```

`app.py` owns sessions and HTTP boundaries.
`engine.py` validates and assembles reports.
`compensation.py` matches reviewed evidence conservatively.
`app.js` renders text safely and manages interactions.
`verify_foundry.py` handles explicit verification.

Sessions expire after fifteen minutes.
The store holds at most 128 entries.
Request matching prevents session substitution.
Client-supplied decisions are rejected.
Exports contain original signals and clarified facts.
Server sessions disappear on restart.

## Report sections

1. Requirement health and evidence status
2. Role scope and capabilities
3. Ideal and minimum profiles
4. Sourcing channels and searches
5. Screening, scorecards and assessments
6. Compensation evidence and limitations

Essential skills drive strict searches.
Broadened searches use alternative essential terms.
Trainable skills remain optional.
Unknown priorities require manager confirmation.
Experience suggestions require human validation.
Seniority describes responsibility and autonomy.
Custom experience ranges require separate confirmation.

## Compensation evidence

The reviewed dataset supports limited matches.
See [the research record](COMPENSATION_RESEARCH.md).
The example uses an India-wide benchmark.
It represents total compensation in INR.
Employment type remains unspecified by its publisher.
The resulting range is directional and low-confidence.
It cannot establish an approved hiring budget.

Run `python generate_samples.py` for offline exports.
The script uses an ephemeral loopback server.
The examples include a museum conservator.
Unsupported roles receive no salary recommendation.

## Foundry integration

See [Microsoft Decision guidance](https://learn.microsoft.com/en-us/azure/foundry/foundry-models/how-to/use-foundry-models-microsoft-decision).
See [Foundry authentication guidance](https://learn.microsoft.com/en-us/azure/foundry/concepts/authentication-authorization-foundry).
Decision 1.1 returns typed numerical judgments.
It supplies no free-form written rationale.
Its bounded decisions support ambiguity classification.
Deployment availability still requires recruiter confirmation.
The deployed model identity remains unverified.

Recruiter clarification has already been requested.
Discovery reportedly returned HTTP 404.
Model listing returned AuthenticationTypeDisabled.
These responses establish no key validity conclusion.
SystemOne inference remains untested.
See [the clarification status](RECRUITER_API_CLARIFICATION.md).

Wait for confirmed authentication and deployment.
Confirm the sample schema and cost allowance.
Use one server-side credential variable only.
Enter credentials through a secure prompt.

```powershell
# Only if the recruiter confirms API-key authentication.
$secure = Read-Host 'Assessment API key' -AsSecureString
$env:HIRING_API_KEY = [System.Net.NetworkCredential]::new('', $secure).Password
$env:HIRING_MODEL = Read-Host 'Confirmed deployment name'
$env:HIRING_ENDPOINT = Read-Host 'Confirmed inference endpoint'
python verify_foundry.py
```

For confirmed bearer authentication, use `HIRING_BEARER_TOKEN`.
Clear the unused credential variable first.
Never paste credentials into source or chat.
Preflight makes no network requests.
After explicit authorization, run `python verify_foundry.py --run-inference`.
That sends one synthetic request.
The `--evaluate` option sends six requests.
It first verifies minimal inference.
Run only after confirmed no-cost authorization.
No discovery or fallback requests occur.

```powershell
Remove-Item Env:HIRING_API_KEY, Env:HIRING_BEARER_TOKEN, Env:HIRING_MODEL -ErrorAction SilentlyContinue
```

## Security and privacy

The server binds to loopback only.
Access logging remains disabled.
Credentials stay in server environment variables.
Redirects cannot forward authentication headers.
Input sizes and response sizes are bounded.
Browser rendering uses text nodes.
Content security policy restricts script sources.
Cross-origin JSON requests are rejected.
Avoid personal and confidential information.
Fairness checks use incomplete local heuristics.
Human review remains mandatory.

This prototype has no user authentication.
Do not expose it publicly.
Local sessions contain request text temporarily.
Exports may contain user-entered information.
Review exports before sharing.

## Verification

See [the traceability matrix](TRACEABILITY.md).
See [the interview guide](INTERVIEW_GUIDE.md).

```powershell
python -m unittest discover -q
python -m py_compile app.py engine.py compensation.py verify_foundry.py generate_samples.py
node --check app.js
python verify_foundry.py
```

Node is optional for application runtime.
Verifier preflight returns blocked without configuration.
That exit status is expected.

## Limitations

Model signals remain uncalibrated and unverified live.
Rules can miss subtle discriminatory language.
Contradictions require human resolution.
Acknowledgement does not resolve conflicting facts.
Custom role quality depends on manager input.
Search syntax varies across sourcing platforms.
No candidate database or live market feed exists.
Compensation coverage is deliberately narrow.
Accessibility checks lack independent certification.
No submission or publication occurred.
