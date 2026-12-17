from __future__ import annotations
from decimal import Decimal, ROUND_HALF_UP
from typing import Any


def _r2(val: float) -> float:
    return float(Decimal(str(val)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def audit_degree_progress(student_record: dict[str, Any], degree_rules: dict[str, Any] | None = None) -> dict[str, Any]:
    rules = degree_rules or {}
    pass_mark = float(rules.get("pass_mark", 10.0))
    eliminatory_mark = float(rules.get("eliminatory_mark", 5.0))
    allow_ue_comp = bool(rules.get("allow_ue_compensation", True))
    allow_sem_comp = bool(rules.get("allow_semester_compensation", True))
    required_credits = int(rules.get("required_credits", 60))
    conditional_min_credits = int(rules.get("conditional_min_credits", 45))

    modules = student_record.get("modules", [])
    by_sem_ue: dict[str, dict[str, list[dict[str, Any]]]] = {}
    for mod in modules:
        sem = str(mod.get("semester", "S1"))
        ue = str(mod.get("ue", "UE1"))
        by_sem_ue.setdefault(sem, {}).setdefault(ue, []).append(mod)

    semesters_out: list[dict[str, Any]] = []
    total_credits_earned = 0
    total_credits_attempted = 0
    weighted_sum_all = 0.0
    total_coef_all = 0.0
    eliminatory_failures: list[dict[str, Any]] = []
    failed_modules: list[dict[str, Any]] = []

    for sem in sorted(by_sem_ue):
        ues_out: list[dict[str, Any]] = []
        sem_wsum = 0.0
        sem_coef = 0.0
        sem_credits_attempted = 0
        sem_credits_earned = 0
        sem_has_elim = False

        for ue in sorted(by_sem_ue[sem]):
            ue_mods = by_sem_ue[sem][ue]
            ue_wsum = 0.0
            ue_coef = 0.0
            ue_credits = 0
            ue_has_elim = False
            mod_statuses = []

            for m in ue_mods:
                grade = float(m["grade"])
                coef = float(m.get("coef", 1.0))
                credits = int(m.get("credits", 0))
                ue_wsum += grade * coef
                ue_coef += coef
                ue_credits += credits
                if grade < eliminatory_mark:
                    ue_has_elim = True
                    sem_has_elim = True
                    eliminatory_failures.append({
                        "module_id": m["id"],
                        "semester": sem,
                        "ue": ue,
                        "grade": grade,
                        "eliminatory_mark": eliminatory_mark,
                    })
                if grade < pass_mark:
                    failed_modules.append({
                        "module_id": m["id"],
                        "name": m.get("name", m["id"]),
                        "semester": sem,
                        "ue": ue,
                        "grade": grade,
                        "coef": coef,
                        "credits": credits,
                    })
                mod_statuses.append({
                    "id": m["id"],
                    "grade": grade,
                    "coef": coef,
                    "credits": credits,
                    "passed_direct": grade >= pass_mark,
                    "eliminatory": grade < eliminatory_mark,
                })

            ue_avg = _r2(ue_wsum / ue_coef) if ue_coef else 0.0
            ue_validated = (ue_avg >= pass_mark) and (not ue_has_elim) and (
                allow_ue_comp or all(ms["passed_direct"] for ms in mod_statuses)
            )
            ues_out.append({
                "ue": ue,
                "average": ue_avg,
                "credits": ue_credits,
                "validated": ue_validated,
                "has_eliminatory": ue_has_elim,
                "modules": mod_statuses,
            })
            sem_wsum += ue_wsum
            sem_coef += ue_coef
            sem_credits_attempted += ue_credits
            if ue_validated:
                sem_credits_earned += ue_credits

        sem_avg = _r2(sem_wsum / sem_coef) if sem_coef else 0.0
        sem_compensated = (
            allow_sem_comp
            and (sem_avg >= pass_mark)
            and (not sem_has_elim)
            and (sem_credits_earned < sem_credits_attempted)
        )
        if sem_compensated:
            sem_credits_earned = sem_credits_attempted

        semesters_out.append({
            "semester": sem,
            "average": sem_avg,
            "credits_attempted": sem_credits_attempted,
            "credits_earned": sem_credits_earned,
            "compensated": sem_compensated,
            "has_eliminatory": sem_has_elim,
            "ues": ues_out,
        })
        total_credits_attempted += sem_credits_attempted
        total_credits_earned += sem_credits_earned
        weighted_sum_all += sem_wsum
        total_coef_all += sem_coef

    overall_avg = _r2(weighted_sum_all / total_coef_all) if total_coef_all else 0.0
    if total_credits_earned >= required_credits and overall_avg >= pass_mark and not eliminatory_failures:
        standing = "promoted"
    elif total_credits_earned >= conditional_min_credits and not eliminatory_failures:
        standing = "conditional"
    else:
        standing = "retained"

    return {
        "student_id": student_record.get("student_id", "unknown"),
        "overall_average": overall_avg,
        "credits_attempted": total_credits_attempted,
        "credits_earned": total_credits_earned,
        "credits_remaining": max(0, required_credits - total_credits_earned),
        "standing": standing,
        "eliminatory_failures": eliminatory_failures,
        "failed_modules": failed_modules,
        "semesters": semesters_out,
    }


def simulate_retake_impact(
    student_record: dict[str, Any],
    degree_rules: dict[str, Any] | None = None,
    target_module_id: str | None = None,
    max_grade: float = 20.0,
) -> dict[str, Any]:
    rules = degree_rules or {}
    baseline = audit_degree_progress(student_record, rules)
    modules = [dict(m) for m in student_record.get("modules", [])]
    candidates = (
        [target_module_id]
        if target_module_id
        else [fm["module_id"] for fm in baseline["failed_modules"]]
    )

    recommendations: list[dict[str, Any]] = []
    for mid in candidates:
        idx = next((i for i, m in enumerate(modules) if m["id"] == mid), None)
        if idx is None:
            continue
        orig_grade = float(modules[idx]["grade"])
        min_passing_grade: float | None = None
        for step in range(int(orig_grade * 2), int(max_grade * 2) + 1):
            trial_grade = step / 2.0
            trial_mods = [dict(m) for m in modules]
            trial_mods[idx]["grade"] = trial_grade
            trial_audit = audit_degree_progress(
                {"student_id": student_record.get("student_id", "unknown"), "modules": trial_mods},
                rules,
            )
            if trial_audit["standing"] == "promoted":
                min_passing_grade = trial_grade
                break
        recommendations.append({
            "module_id": mid,
            "current_grade": orig_grade,
            "min_grade_for_promotion": min_passing_grade,
            "achievable_alone": min_passing_grade is not None,
        })

    return {
        "student_id": student_record.get("student_id", "unknown"),
        "baseline_standing": baseline["standing"],
        "baseline_average": baseline["overall_average"],
        "retake_targets": recommendations,
    }
