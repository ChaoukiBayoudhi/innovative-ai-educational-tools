from __future__ import annotations

import re
from typing import Any

_GENERIC_PRAISE = re.compile(
    r"\b(good job|well done|great work|nice|excellent effort)\b",
    re.I,
)
_ACTIONABLE = re.compile(
    r"\b(next|try|revise|add|clarify|improve|consider|focus on|should)\b",
    re.I,
)
_GROWTH = re.compile(r"\b(yet|practice|develop|progress|learning|improve)\b", re.I)
_SPECIFIC = re.compile(r"\b(because|for example|e\.g\.|specifically|line|paragraph|section)\b", re.I)


def audit_feedback(
    comments: list[dict[str, Any]],
    rubric_criteria: list[str] | None = None,
) -> dict[str, Any]:
    """Audit instructor comments against Nicol-style formative feedback heuristics."""
    if not comments:
        raise ValueError("comments must be non-empty")

    criteria = [str(c).lower() for c in (rubric_criteria or [])]
    rows: list[dict[str, Any]] = []
    issue_total = 0

    for c in comments:
        text = str(c.get("text", ""))
        cid = str(c.get("id", len(rows) + 1))
        issues: list[str] = []
        signals = {
            "actionable_next_step": bool(_ACTIONABLE.search(text)),
            "generic_praise": bool(_GENERIC_PRAISE.search(text)),
            "growth_phrasing": bool(_GROWTH.search(text)),
            "specificity": bool(_SPECIFIC.search(text)) or len(text.split()) >= 20,
            "rubric_tie": False,
        }
        if signals["generic_praise"] and not signals["actionable_next_step"]:
            issues.append("generic_praise_without_action")
        if not signals["actionable_next_step"]:
            issues.append("missing_actionable_next_step")
        if not signals["specificity"]:
            issues.append("low_specificity")
        if criteria:
            text_l = text.lower()
            tied = any(cr in text_l for cr in criteria)
            signals["rubric_tie"] = tied
            if not tied:
                issues.append("rubric_criterion_not_referenced")
        else:
            signals["rubric_tie"] = True
        if not signals["growth_phrasing"]:
            issues.append("limited_growth_language")

        score = sum(
            1
            for k, v in signals.items()
            if v and k not in {"generic_praise"}
        ) - (1 if signals["generic_praise"] and not signals["actionable_next_step"] else 0)
        issue_total += len(issues)
        rows.append(
            {
                "comment_id": cid,
                "signals": signals,
                "issues": issues,
                "quality_score": max(0, score),
                "nicol_aligned": len(issues) <= 1,
            }
        )

    return {
        "comment_count": len(rows),
        "audited": rows,
        "total_issues": issue_total,
        "mean_quality_score": round(sum(r["quality_score"] for r in rows) / len(rows), 4),
        "nicol_pass_rate": round(sum(1 for r in rows if r["nicol_aligned"]) / len(rows), 4),
    }