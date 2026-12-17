from __future__ import annotations
from typing import Any


def evaluate_attendance_standing(
    records: list[dict[str, Any]],
    policy: dict[str, Any] | None = None,
) -> dict[str, Any]:
    pol = policy or {}
    total_sessions = int(pol.get("total_sessions", 14))
    max_unjustified_rate = float(pol.get("max_unjustified_rate", 0.25))
    warning_margin = int(pol.get("warning_margin_sessions", 1))
    justified_weight = float(pol.get("justified_weight", 0.0))

    max_allowed = int(total_sessions * max_unjustified_rate)
    by_student: dict[str, dict[str, Any]] = {}
    for r in records:
        sid = str(r["student_id"])
        status = str(r.get("status", "present")).lower()
        st = by_student.setdefault(sid, {"present": 0, "absent_unjustified": 0, "absent_justified": 0, "late": 0})
        if status == "absent_unjustified":
            st["absent_unjustified"] += 1
        elif status == "absent_justified":
            st["absent_justified"] += 1
        elif status == "late":
            st["late"] += 1
        else:
            st["present"] += 1

    students_out: list[dict[str, Any]] = []
    at_risk: list[str] = []
    barred: list[str] = []

    for sid in sorted(by_student):
        st = by_student[sid]
        effective_abs = st["absent_unjustified"] + justified_weight * st["absent_justified"]
        remaining = max_allowed - effective_abs
        if effective_abs > max_allowed:
            standing = "barred_needs_makeup"
            barred.append(sid)
        elif remaining <= warning_margin:
            standing = "warning"
            at_risk.append(sid)
        else:
            standing = "eligible"
        students_out.append({
            "student_id": sid,
            **st,
            "effective_absences": round(effective_abs, 2),
            "remaining_absence_budget": round(max(0.0, remaining), 2),
            "standing": standing,
        })

    return {
        "policy_max_allowed_absences": max_allowed,
        "total_sessions": total_sessions,
        "students": students_out,
        "warning_students": at_risk,
        "barred_students": barred,
    }


def audit_attendance_ledger(records: list[dict[str, Any]]) -> dict[str, Any]:
    seen: set[tuple[str, str]] = set()
    duplicates: list[dict[str, Any]] = []
    missing_proof: list[dict[str, Any]] = []
    for r in records:
        key = (str(r["student_id"]), str(r.get("session_id", r.get("date", ""))))
        if key in seen:
            duplicates.append({"student_id": key[0], "session_id": key[1]})
        else:
            seen.add(key)
        if str(r.get("status", "")).lower() == "absent_justified" and not r.get("proof_ref"):
            missing_proof.append({"student_id": key[0], "session_id": key[1]})
    return {
        "clean": not duplicates and not missing_proof,
        "duplicate_count": len(duplicates),
        "missing_proof_count": len(missing_proof),
        "duplicates": duplicates,
        "missing_proof": missing_proof,
    }
