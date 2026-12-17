from __future__ import annotations

from typing import Any

FRAMEWORK_OUTCOMES: dict[str, list[str]] = {
    "ABET-EAC": [f"SO{i}" for i in range(1, 8)],
    "EUR-ACE": [f"KA{i}" for i in range(1, 9)],
    "CTI": [f"CTI{i}" for i in range(1, 7)],
    "AACSB": [f"AACSB{i}" for i in range(1, 6)],
}


def list_frameworks() -> dict[str, Any]:
    """Return supported accreditation frameworks and outcome codes."""
    return {
        "frameworks": [
            {"id": k, "outcomes": v, "outcome_count": len(v)}
            for k, v in sorted(FRAMEWORK_OUTCOMES.items())
        ]
    }


def build_clo_outcome_matrix(
    clos: list[dict[str, Any]],
    framework: str,
) -> dict[str, Any]:
    """Map course learning outcomes to framework outcome codes."""
    key = framework.strip().upper()
    if key == "ABET-EAC":
        key = "ABET-EAC"
    elif key not in FRAMEWORK_OUTCOMES and framework in FRAMEWORK_OUTCOMES:
        key = framework
    outcomes = FRAMEWORK_OUTCOMES.get(key) or FRAMEWORK_OUTCOMES.get(framework)
    if not outcomes:
        raise ValueError(f"unknown framework: {framework}")
    if not clos:
        raise ValueError("clos must be non-empty")

    rows: list[dict[str, Any]] = []
    covered: set[str] = set()
    for clo in clos:
        clo_id = str(clo.get("id", ""))
        if not clo_id:
            raise ValueError("each CLO must have an id")
        mapped = [str(x) for x in clo.get("outcomes", clo.get("maps_to", []))]
        valid = [m for m in mapped if m in outcomes]
        invalid = [m for m in mapped if m not in outcomes]
        for m in valid:
            covered.add(m)
        rows.append(
            {
                "clo_id": clo_id,
                "description": clo.get("description", ""),
                "mapped_outcomes": valid,
                "invalid_outcomes": invalid,
            }
        )

    gaps = [o for o in outcomes if o not in covered]
    return {
        "framework": key,
        "outcomes": outcomes,
        "matrix": rows,
        "outcomes_covered": sorted(covered),
        "outcomes_uncovered": gaps,
        "coverage_rate": round(len(covered) / len(outcomes), 4) if outcomes else 0.0,
    }


def audit_evidence_gaps(
    matrix_result: dict[str, Any],
    assessments: list[dict[str, Any]],
    artifacts: list[dict[str, Any]],
) -> dict[str, Any]:
    """Flag framework outcomes that lack linked assessments or artifacts."""
    if not matrix_result or "outcomes" not in matrix_result:
        raise ValueError("matrix_result must include outcomes list")

    evidenced: set[str] = set(matrix_result.get("outcomes_covered", []))
    for item in assessments:
        for o in item.get("outcomes", item.get("maps_to", [])):
            evidenced.add(str(o))
    for item in artifacts:
        for o in item.get("outcomes", item.get("maps_to", [])):
            evidenced.add(str(o))

    all_outcomes = [str(x) for x in matrix_result["outcomes"]]
    gaps = [o for o in all_outcomes if o not in evidenced]
    assessment_links = sum(len(a.get("outcomes", a.get("maps_to", []))) for a in assessments)
    return {
        "framework": matrix_result.get("framework"),
        "evidence_gaps": gaps,
        "gap_count": len(gaps),
        "fully_evidenced": len(gaps) == 0,
        "assessment_outcome_links": assessment_links,
        "artifact_count": len(artifacts),
    }