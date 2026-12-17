"""Certainty-Based Marking (Gardner-Medwin CBM), Brier score, and calibration diagnostics."""

from __future__ import annotations

from typing import Any

# Standard Gardner-Medwin CBM payoff matrix:
#   C1 (low):  correct +1, wrong  0
#   C2 (mid):  correct +2, wrong -2
#   C3 (high): correct +3, wrong -6
_CBM_MATRIX = {
    1: (1, 0),
    2: (2, -2),
    3: (3, -6),
}


def score_cbm_responses(responses: list[dict[str, Any]]) -> dict[str, Any]:
    """Compute CBM score, Brier score, calibration error, and lucky-guess / dangerous-misconception counts."""
    if not responses:
        raise ValueError("responses must be non-empty.")

    cbm_total = 0
    brier_sum = 0.0
    conf_sum = 0.0
    acc_sum = 0.0
    dangerous_misconceptions = 0  # high confidence + wrong
    lucky_low_conf = 0            # low confidence + right
    details: list[dict[str, Any]] = []

    for r in responses:
        correct = bool(r["correct"])
        y = 1.0 if correct else 0.0
        # Accept either explicit probability p in [0,1] or CBM tier certainty_level in {1,2,3}
        if "certainty_level" in r:
            lvl = int(r["certainty_level"])
            if lvl not in _CBM_MATRIX:
                raise ValueError("certainty_level must be 1, 2, or 3.")
            p = {1: 0.45, 2: 0.72, 3: 0.92}[lvl]
        else:
            p = max(0.0, min(1.0, float(r.get("confidence_prob", 0.5))))
            lvl = 1 if p < 0.60 else (2 if p < 0.80 else 3)

        pts = _CBM_MATRIX[lvl][0] if correct else _CBM_MATRIX[lvl][1]
        brier = (p - y) ** 2
        cbm_total += pts
        brier_sum += brier
        conf_sum += p
        acc_sum += y

        if lvl == 3 and not correct:
            dangerous_misconceptions += 1
            tag = "dangerous_misconception"
        elif lvl == 1 and correct:
            lucky_low_conf += 1
            tag = "tentative_or_guess"
        elif lvl == 3 and correct:
            tag = "calibrated_mastery"
        else:
            tag = "developing"

        details.append({
            "item_id": r.get("item_id", ""),
            "correct": correct,
            "certainty_level": lvl,
            "confidence_prob": round(p, 2),
            "cbm_points": pts,
            "brier_error": round(brier, 4),
            "diagnostic_tag": tag,
        })

    n = len(responses)
    mean_acc = acc_sum / n
    mean_conf = conf_sum / n
    mean_brier = brier_sum / n
    overconfidence_bias = mean_conf - mean_acc

    if overconfidence_bias > 0.15:
        profile = "overconfident"
    elif overconfidence_bias < -0.15:
        profile = "underconfident"
    else:
        profile = "well_calibrated"

    return {
        "n_items": n,
        "raw_accuracy": round(mean_acc, 3),
        "mean_confidence": round(mean_conf, 3),
        "overconfidence_bias": round(overconfidence_bias, 3),
        "cbm_score": cbm_total,
        "cbm_max_possible": n * 3,
        "mean_brier_score": round(mean_brier, 4),
        "calibration_profile": profile,
        "dangerous_misconceptions": dangerous_misconceptions,
        "tentative_or_lucky_correct": lucky_low_conf,
        "items": details,
    }
