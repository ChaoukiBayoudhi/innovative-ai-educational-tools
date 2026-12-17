from __future__ import annotations
from typing import Any


def triage_grade_appeals(appeals: list[dict[str, Any]], sla_days: int = 5) -> dict[str, Any]:
    out: list[dict[str, Any]] = []
    arithmetic_errors = 0
    overdue = 0

    for a in appeals:
        parts = [float(x) for x in a.get("component_scores", [])]
        recorded = float(a.get("recorded_total", 0.0))
        computed = round(sum(parts), 2) if parts else recorded
        diff = round(computed - recorded, 2)
        age_days = int(a.get("age_days", 0))
        is_overdue = age_days > sla_days
        if is_overdue:
            overdue += 1

        if abs(diff) > 1e-6:
            category = "arithmetic_error"
            priority = 1
            arithmetic_errors += 1
        elif a.get("ungraded_item"):
            category = "ungraded_item"
            priority = 2
        elif not a.get("evidence_attached", True):
            category = "missing_evidence"
            priority = 4
        else:
            category = "rubric_interpretation"
            priority = 3

        out.append({
            "appeal_id": a["id"],
            "student_id": a.get("student_id", "unknown"),
            "category": category,
            "priority": priority,
            "computed_total": computed,
            "recorded_total": recorded,
            "score_delta": diff,
            "age_days": age_days,
            "sla_overdue": is_overdue,
        })

    out.sort(key=lambda x: (x["priority"], -x["age_days"], x["appeal_id"]))
    return {
        "total_appeals": len(out),
        "arithmetic_error_count": arithmetic_errors,
        "sla_overdue_count": overdue,
        "triaged": out,
    }


def audit_extension_equity(requests: list[dict[str, Any]]) -> dict[str, Any]:
    by_cat: dict[str, list[dict[str, Any]]] = {}
    for r in requests:
        cat = str(r.get("reason_category", "other")).lower()
        by_cat.setdefault(cat, []).append(r)

    summary: dict[str, dict[str, Any]] = {}
    inconsistency_flags: list[str] = []
    for cat, items in sorted(by_cat.items()):
        approved = [x for x in items if x.get("approved")]
        denied = [x for x in items if not x.get("approved")]
        avg_days = round(sum(float(x.get("days_granted", 0)) for x in approved) / len(approved), 2) if approved else 0.0
        rate = round(len(approved) / len(items), 2)
        summary[cat] = {
            "count": len(items),
            "approval_rate": rate,
            "mean_days_granted": avg_days,
        }
        if approved and denied:
            inconsistency_flags.append(
                f"Mixed decisions in '{cat}': {len(approved)} approved, {len(denied)} denied"
            )

    return {"by_category": summary, "inconsistency_flags": inconsistency_flags}
