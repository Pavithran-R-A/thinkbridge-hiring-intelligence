"""Conservative matching of compensation evidence."""
from datetime import date
import math
import re


# Reviewed against the publisher's compensation table. Employment type is
# unstated, so this is directional total compensation, never an approved offer.
RECORDS = ({
    "source_id": "instahyre-ai-early",
    "source": "Instahyre, AI/ML Engineer Salary in India 2026",
    "url": "https://resources.instahyre.com/blog/ai-engineer-salary-in-india/",
    "source_date": "2026-05-14",
    "observation_period": "2025–26",
    "role_title": "AI Engineer (production)",
    "role_level": "Early career",
    "experience_band": "2–4 years",
    "source_band": "Early career (2–4 years)",
    "geography": "India",
    "employment_type": "unspecified",
    "currency": "INR", "period": "annual", "basis": "total compensation",
    "low": 2200000, "high": 3800000,
    "source_type": "external benchmark",
    "methodology": "Publisher reports internal hiring data across 8,000+ technology roles. Role-level sample sizes and employment types are undisclosed. Includes base, target bonus and averaged equity.",
},)

REFERENCE_RECORDS = ({
    "source": "Adecco India Salary Guide 2026, AI & Digital Technology",
    "url": "https://www.adecco.com/en-in/-/media/project/adecco/adeccoin/image/employer/salary-guide/adecco%20india%20salary%20guid-2026.pdf#page=39",
    "source_date": "2026 edition; exact publication date unstated",
    "geography": "India", "role": "Machine Learning Engineer",
    "seniority": "Experience bands; responsibility levels unspecified",
    "currency_and_period": "INR; pay period and components unconfirmed",
    "methodology": "India survey conducted October–November 2025. Role-level sample size is unstated.",
    "published_observations": ["0–3 years: INR 700,000–1,500,000", "3–7 years: INR 1,200,000–3,000,000",
                               "7–10 years: INR 3,000,000–5,500,000", "10–15 years: INR 5,500,000–8,000,000",
                               "15+ years: INR 6,000,000–9,000,000"],
    "limitations": "Reference only. The table does not establish pay period, compensation components or employment type.",
},)

FIELDS = ("currency", "period", "basis", "source", "source_date", "geography",
          "role_title", "role_level", "employment_type", "source_type")
EXTRA = ("source_id",)


def normalized(value):
    return " ".join(str(value or "").casefold().replace("–", "-").split())


def current_record(record, today):
    published = date.fromisoformat(record["source_date"])
    return 0 <= (today - published).days <= 730


def matching_references(context, today):
    return [dict(record) for record in REFERENCE_RECORDS
            if today.year == 2026 and normalized(record["role"]) == normalized(context.get("role"))
            and normalized(record["geography"]) == normalized(context.get("geography"))]


def evaluate_compensation(evidence, context, today=None):
    today = today or date.today()
    result = {"range": None, "range_kind": None, "confidence": "Insufficient evidence",
              "evidence": None, "published_reference_evidence": matching_references(context, today),
              "limitations": "No comparable evidence is available. Confirm role, location, level and pay basis."}
    if evidence is None:
        matches = [r for r in RECORDS if current_record(r, today) and all(normalized(r[a]) == normalized(context.get(b))
                   for a, b in (("role_title", "role"), ("role_level", "level"),
                                ("geography", "geography"), ("currency", "currency"),
                                ("period", "period"), ("basis", "basis")))]
        matches = [r for r in matches if normalized(r["experience_band"]) == normalized(context.get("experience_range"))]
        if not matches:
            return result
        record = matches[0]
        if normalized(context.get("employment")) not in ("full-time", "permanent"):
            return result
        return result | {"range": [record["low"], record["high"]], "range_kind": "directional market benchmark",
                         "currency": record["currency"], "period": record["period"],
                         "confidence": "Low confidence, directional total compensation",
                         "evidence": dict(record),
                         "limitations": "Employment type is unspecified in the source. Confirm employment terms, employer mix and role scope before using this range. This is total compensation, not base salary or an approved budget."}
    if not isinstance(evidence, dict) or set(evidence) - set(FIELDS + EXTRA + ("low", "high")):
        raise ValueError("Invalid compensation input.")
    if any(not isinstance(evidence.get(k), str) or not evidence[k].strip() for k in FIELDS):
        raise ValueError("Complete compensation scope and source metadata.")
    low, high = evidence.get("low"), evidence.get("high")
    if any(type(x) not in (float, int) or not math.isfinite(x) for x in (low, high)) or low <= 0 or high < low:
        raise ValueError("Enter an ordered, positive compensation range.")
    try:
        source_date = date.fromisoformat(evidence["source_date"])
    except ValueError:
        raise ValueError("Enter the source date as YYYY-MM-DD.") from None
    reasons = []
    if source_date > today:
        reasons.append("Source date is in the future.")
    if (today - source_date).days > 730:
        reasons.append("Source is more than two years old.")
    category = normalized(evidence["source_type"])
    if category not in ("approved internal budget", "external benchmark"):
        reasons.append("Evidence category is unsupported.")
    for field, key in (("role_title", "role"), ("role_level", "level"), ("geography", "geography"),
                       ("employment_type", "employment"), ("currency", "currency"),
                       ("period", "period"), ("basis", "basis")):
        if not context.get(key) or normalized(evidence[field]) != normalized(context[key]):
            reasons.append(f"{field.replace('_', ' ').capitalize()} does not match confirmed scope.")
    if evidence["currency"].upper() not in ("INR", "USD", "GBP", "EUR", "CAD", "AUD", "SGD"):
        reasons.append("Currency is unsupported.")
    if normalized(evidence["period"]) not in ("annual", "monthly", "hourly") or normalized(evidence["basis"]) not in ("base salary", "total compensation"):
        reasons.append("Pay period or compensation basis is unsupported.")
    if category == "external benchmark":
        record = next((r for r in RECORDS if r["source_id"] == evidence.get("source_id")), None)
        if not record or any(normalized(record.get(k)) != normalized(evidence.get(k)) for k in
                             ("source", "source_date", "role_title", "role_level", "geography", "currency", "period", "basis", "low", "high")):
            reasons.append("External benchmark is not a reviewed matching record.")
        elif normalized(record["employment_type"]) != "unspecified" and normalized(record["employment_type"]) != normalized(context.get("employment")):
            reasons.append("Source employment type differs.")
        elif normalized(record["employment_type"]) == "unspecified" and normalized(context.get("employment")) not in ("full-time", "permanent"):
            reasons.append("Source does not establish this employment type.")
        if record and normalized(record["experience_band"]) != normalized(context.get("experience_range")):
            reasons.append("Source experience band does not match confirmed scope.")
    if reasons:
        return result | {"evidence": dict(evidence), "limitations": " ".join(reasons)}
    internal = category == "approved internal budget"
    return result | {"range": [low, high], "range_kind": "approved internal budget" if internal else "directional market benchmark",
                     "currency": evidence["currency"], "period": evidence["period"], "evidence": dict(evidence),
                     "confidence": "User-reported approval" if internal else "Low confidence, directional",
                     "limitations": "Approval is user-reported and unverified." if internal else
                     "Source employment type may be unspecified. Confirm role, employment terms and total compensation components."}
