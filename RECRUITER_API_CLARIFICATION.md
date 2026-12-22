# API clarification status

Recruiter clarification was already sent.
No further message is needed currently.

## Observed discovery results

The user reported authenticated discovery HTTP 404.
The response indicated resource not found.
The alternate listing returned AuthenticationTypeDisabled.
Key-based authentication was disabled for that route.
These results cannot establish key validity.
No SystemOne inference was attempted.

## Pending recruiter confirmation

- Supported authentication for SystemOne inference.
- Exact authorized deployment name.
- Underlying model identity and version.
- Working synthetic request and response example.
- Explicit no-cost inference and evaluation allowance.

## Integration safeguards

The endpoint remains fixed to the assessment resource.
The verifier performs no discovery.
Preflight makes no network requests.
Inference requires explicit command-line opt-in.
Exactly one credential method must be configured.
The verifier checks expected model identity.
Schema and identity require actual verification.

After confirmation, run minimal inference first.
Run labelled evaluation only with cost authorization.
Never include credentials in reports or messages.
