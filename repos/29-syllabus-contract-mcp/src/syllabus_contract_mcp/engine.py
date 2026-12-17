from __future__ import annotations

import re
from typing import Any

_DATE = re.compile(
    r"\b(\d{4}-\d{2}-\d{2}|\d{1,2}[/-]\d{1,2}[/-]\d{2,4}|(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s+\d{1,2},?\s+\d{4})\b",
    re.I,
)
_WEIGHT = re.compile(r"(\d{1,3})\s*%")
_SECTION = re.compile(
    r"^(grading|assessment|policies|schedule|calendar|late work|academic integrity)\s*:?\s*$",
    re.I | re.M,
)


def parse_syllabus_contract(text: str) -> dict[str, Any]:
    """Extract syllabus contract sections, weights, and cited dates."""
    if not text or not text.strip():
        raise ValueError("text must be non-empty")

    sections: dict[str, str] = {}
    current = "preamble"
    buf: list[str] = []
    for line in text.splitlines():
        m = _SECTION.match(line.strip())
        if m:
            sections[current] = "\n".join(buf).strip()
            current = m.group(1).lower()
            buf = []
        else:
            buf.append(line)
    sections[current] = "\n".join(buf).strip()

    weights = [int(m.group(1)) for m in _WEIGHT.finditer(text)]
    dates = [m.group(1) for m in _DATE.finditer(text)]
    weight_total = sum(weights)

    return {
        "sections": sections,
        "assessment_weights_percent": weights,
        "weight_total_percent": weight_total,
        "weight_total_valid": weight_total == 100 or weight_total == 0,
        "dates_found": dates,
        "date_count": len(dates),
    }


def verify_against_calendar(
    contract: dict[str, Any],
    calendar_dates: list[str],
) -> dict[str, Any]:
    """Check syllabus dates against an authoritative calendar list."""
    cited = [str(d) for d in contract.get("dates_found", [])]
    cal = [str(d) for d in calendar_dates]
    cal_set = set(cal)
    missing_in_calendar = [d for d in cited if d not in cal_set]
    extra_in_calendar = [d for d in cal if d not in set(cited)]
    return {
        "cited_dates": cited,
        "calendar_dates": cal,
        "missing_in_calendar": missing_in_calendar,
        "extra_in_calendar": extra_in_calendar,
        "aligned": not missing_in_calendar,
    }


def audit_syllabus_contract(
    text: str,
    calendar_dates: list[str] | None = None,
) -> dict[str, Any]:
    """Parse syllabus contract and optionally verify calendar alignment."""
    contract = parse_syllabus_contract(text)
    issues: list[str] = []
    if not contract["weight_total_valid"] and contract["assessment_weights_percent"]:
        issues.append(
            f"assessment weights sum to {contract['weight_total_percent']}, expected 100"
        )
    required = ("grading", "policies")
    for sec in required:
        if not contract["sections"].get(sec, "").strip():
            issues.append(f"missing or empty section: {sec}")

    calendar_check = None
    if calendar_dates is not None:
        calendar_check = verify_against_calendar(contract, calendar_dates)
        if not calendar_check["aligned"]:
            issues.append("syllabus dates not fully aligned with calendar")

    return {
        "contract": contract,
        "calendar_check": calendar_check,
        "issue_count": len(issues),
        "issues": issues,
        "audit_pass": len(issues) == 0,
    }