# HireBrief interview guide

## Architecture

```text
Request → validated analysis → server session
        → clarification review → report assembly
        → server provenance → JSON or PDF
```

The browser manages interaction and presentation.
The server validates every report request.
Model decisions remain separate from human facts.
Offline signals come from a fixed fixture.
The report never ranks actual candidates.

## Decisions to defend

### Typed decisions

- **Code** sends bounded classification questions.
- **Reason** makes responses easier to validate.
- **Alternative** uses a generative drafting model.
- **Failure** thresholds can misclassify ambiguous requests.
- **Test** malformed responses and labelled cases.
- **Debug** inspect sanitized status and schemas.
- **Ask** why avoid generated rationales?

Decision 1.1 returns numerical judgments.
Written rationale comes from explicit application rules.
Live model behavior remains unverified.

### Server-owned provenance

- **Code** stores analysis behind random identifiers.
- **Reason** prevents client decision substitution.
- **Alternative** signs a client-carried payload.
- **Failure** expiry requires another validation.
- **Test** tampering, mismatches and expiry.
- **Debug** follow analyze, review and report.
- **Ask** why bound session memory?

Sessions last fifteen minutes.
At most 128 entries remain stored.
Exports receive provenance directly from the server.

### Clarification and fairness

- **Code** checks combined text and priorities.
- **Reason** catches contradictions introduced during clarification.
- **Alternative** asks structured questions exclusively.
- **Failure** rules miss unfamiliar phrasing.
- **Test** adversarial fields and conflicting constraints.
- **Debug** inspect issue identifiers and acknowledgements.
- **Ask** what can heuristics miss?

Acknowledgement preserves unresolved uncertainty.
It cannot resolve contradictory requirements.
Recruiters must confirm conflicting facts independently.

### Skills and custom roles

- **Code** separates essential and preferred skills.
- **Reason** prevents accidental mandatory screening.
- **Alternative** maintains larger occupational taxonomies.
- **Failure** free text can remain unclassified.
- **Test** Python, REST APIs and Kubernetes.
- **Debug** compare searches, filters and assessments.
- **Ask** how do unconventional roles work?

Custom roles use manager-entered responsibilities and skills.
The museum example demonstrates domain-specific targeting.
Strict searches require confirmed essential terms.
Broadened searches allow alternative essential terms.
Preferred skills remain optional differentiators.

### Compensation evidence

- **Code** matches dated, scoped evidence.
- **Reason** avoids unsupported salary recommendations.
- **Alternative** displays broad generic salary estimates.
- **Failure** publisher employment details remain incomplete.
- **Test** future dates and mismatched scopes.
- **Debug** inspect source metadata and limitations.
- **Ask** why distinguish budget from benchmark?

The Instahyre example is directional.
Its range includes bonus and equity.
Employment type remains unspecified by the publisher.
Adecco supplies reference context without confirmed pay basis.
Unsupported roles deliberately receive no recommendation.

### Selection and oversight

- **Code** supplies structured questions and scorecards.
- **Reason** makes evidence consistently reviewable.
- **Alternative** uses unstructured interview notes.
- **Failure** weighted totals can imply false precision.
- **Test** weights, skills and evidence alignment.
- **Debug** compare rubric and confirmed requirements.
- **Ask** who makes hiring decisions?

Scorecard weights total one hundred.
Ratings require documented job-related evidence.
Missing resume evidence requires human follow-up.
No automatic rejection occurs.

### Local security and interface

- **Code** uses loopback and safe text rendering.
- **Reason** limits exposure and injection risks.
- **Alternative** adds authenticated hosted infrastructure.
- **Failure** local access remains broadly trusted.
- **Test** origin checks and keyboard navigation.
- **Debug** inspect console and network status.
- **Ask** why avoid public deployment?

Credentials remain server-side environment variables.
Redirects cannot forward credentials.
No request bodies enter access logs.
Browser exports require explicit user actions.

## Ten-minute demonstration

| Time | Demonstration |
|---|---|
| 0:00–1:00 | Introduce the recruiter workflow. |
| 1:00–2:00 | Explain server-owned provenance. |
| 2:00–3:00 | Load and validate the offline example. |
| 3:00–4:30 | Enter conflicting location requirements. |
| 4:30–5:30 | Resolve the conflict and confirm skills. |
| 5:30–6:30 | Generate the custom production AI role. |
| 6:30–7:30 | Review searches and optional skills. |
| 7:30–8:30 | Inspect screening and scorecard evidence. |
| 8:30–9:15 | Explain directional compensation and limitations. |
| 9:15–10:00 | Export JSON, print, explain blockers. |

Use [the evidence example](compensation_example.json) as backup.
Choose the custom role title **AI Engineer (production)**.
Enter **Early career** as seniority.
Enter **2–4 years** separately as experience.
Enter **India** and **Full-time** for scope.
Select INR, annual, total compensation.
Use Python and REST APIs as essential.
Mark Kubernetes as trainable.
The benchmark requires exact matching fields.

## Technical question bank

**Why separate model signals from facts?**  
Probabilities are uncalibrated judgments requiring human verification.

**What happens after session expiry?**  
The recruiter must validate the request again.

**Why reject client decision probabilities?**  
They could falsify analysis provenance.

**How are competing requirements handled?**  
Rules flag conflicts before report generation.

**Can acknowledgement settle a contradiction?**  
No. The draft preserves unresolved uncertainty.

**Why exclude trainable skills from filters?**  
They lack confirmed day-one necessity.

**How does the evidence matcher abstain?**  
It rejects incompatible scope and stale sources.

**What does the salary example represent?**  
Directional India-wide total compensation, with limitations.

**How would live evaluation work?**  
Run labelled cases after recruiter authorization.
Inspect errors, thresholds and false flags.
The harness reports checks without accuracy claims.

**What remains unverified?**  
Authentication, deployment, schema and live decisions.
Independent accessibility certification also remains outstanding.

**What did AI assistance contribute?**  
AI assisted implementation, testing and documentation.
Explain your own review and verification honestly.
