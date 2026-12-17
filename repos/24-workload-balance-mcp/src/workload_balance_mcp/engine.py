from __future__ import annotations
from typing import Any


def audit_student_deadlines(
    assessments: list[dict[str, Any]],
    week_cap_weight: float = 3.0,
) -> dict[str, Any]:
    by_week: dict[int, list[dict[str, Any]]] = {}
    for a in assessments:
        w = int(a["week"])
        by_week.setdefault(w, []).append(a)

    all_weeks = sorted(by_week)
    week_loads: dict[int, float] = {
        w: round(sum(float(x.get("weight", 1.0)) for x in by_week[w]), 2) for w in all_weeks
    }
    congested = [w for w in all_weeks if week_loads[w] > week_cap_weight]

    suggestions: list[dict[str, Any]] = []
    if congested:
        lightest_week = min(range(min(all_weeks), max(all_weeks) + 2), key=lambda wk: week_loads.get(wk, 0.0))
        for w in congested:
            heaviest = max(by_week[w], key=lambda x: float(x.get("weight", 1.0)))
            suggestions.append({
                "assessment": heaviest["title"],
                "from_week": w,
                "to_week": lightest_week,
                "weight": float(heaviest.get("weight", 1.0)),
            })

    return {
        "week_cap_weight": week_cap_weight,
        "week_loads": week_loads,
        "congested_weeks": congested,
        "suggestions": suggestions,
    }


def balance_faculty_service_load(
    faculty_members: list[dict[str, Any]],
    coeffs: dict[str, float] | None = None,
) -> dict[str, Any]:
    c = coeffs or {"cm": 1.5, "td": 1.0, "tp": 0.75, "pfe_supervision": 4.0, "jury": 2.0}
    out: list[dict[str, Any]] = []
    totals: list[float] = []
    for f in faculty_members:
        td_eq = (
            float(f.get("cm_hours", 0.0)) * c["cm"]
            + float(f.get("td_hours", 0.0)) * c["td"]
            + float(f.get("tp_hours", 0.0)) * c["tp"]
            + float(f.get("pfe_count", 0.0)) * c["pfe_supervision"]
            + float(f.get("jury_count", 0.0)) * c["jury"]
        )
        quota = float(f.get("quota_td_eq", 192.0))
        delta = round(td_eq - quota, 2)
        status = "overloaded" if delta > 0 else ("underloaded" if delta < 0 else "balanced")
        out.append({
            "name": f["name"],
            "td_equivalent": round(td_eq, 2),
            "quota_td_eq": quota,
            "delta": delta,
            "status": status,
        })
        totals.append(round(td_eq, 2))

    spread = round(max(totals) - min(totals), 2) if totals else 0.0
    return {"faculty": out, "load_spread_td_eq": spread}
