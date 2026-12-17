"""Compute Cohen's kappa, quadratic weighted agreement, mean bias, and vague-rubric flags."""

from __future__ import annotations

import re
from collections import Counter
from typing import Any

_VAGUE_TERMS = (
    "good", "adequate", "appropriate", "reasonable", "mostly", "somewhat",
    "generally", "fair", "acceptable", "well-written", "clear enough", "some",
    "bien", "assez bien", "approprié", "suffisant", "quelques",
)


def compute_inter_rater_reliability(
    rater_a: list[int],
    rater_b: list[int],
    min_score: int | None = None,
    max_score: int | None = None,
) -> dict[str, Any]:
    """Compute exact agreement, Cohen's kappa, quadratic weighted kappa, and grader bias."""
    if len(rater_a) != len(rater_b) or not rater_a:
        raise ValueError("rater_a and rater_b must be non-empty lists of equal length.")
    n = len(rater_a)
    exact = sum(1 for a, b in zip(rater_a, rater_b) if a == b) / n
    within_one = sum(1 for a, b in zip(rater_a, rater_b) if abs(a - b) <= 1) / n
    mean_bias = sum(a - b for a, b in zip(rater_a, rater_b)) / n

    ca, cb = Counter(rater_a), Counter(rater_b)
    labels = sorted(set(rater_a) | set(rater_b))
    pe = sum((ca[k] / n) * (cb[k] / n) for k in labels)
    kappa = ((exact - pe) / (1.0 - pe)) if (1.0 - pe) > 1e-12 else 1.0

    # Quadratic Weighted Kappa (QWK)
    lo = min_score if min_score is not None else min(labels)
    hi = max_score if max_score is not None else max(labels)
    span = max(1, hi - lo)
    obs_num = sum(((a - b) / span) ** 2 for a, b in zip(rater_a, rater_b)) / n
    exp_num = sum(
        (ca[i] / n) * (cb[j] / n) * (((i - j) / span) ** 2)
        for i in labels for j in labels
    )
    qwk = (1.0 - obs_num / exp_num) if exp_num > 1e-12 else 1.0

    if qwk >= 0.80:
        band = "excellent"
    elif qwk >= 0.60:
        band = "substantial"
    elif qwk >= 0.40:
        band = "moderate"
    else:
        band = "poor_needs_recalibration"

    return {
        "n_submissions": n,
        "exact_agreement": round(exact, 3),
        "within_one_agreement": round(within_one, 3),
        "cohens_kappa": round(kappa, 3),
        "quadratic_weighted_kappa": round(qwk, 3),
        "mean_bias_a_minus_b": round(mean_bias, 3),
        "reliability_band": band,
    }


def audit_rubric_ambiguity(criteria: list[dict[str, Any]]) -> dict[str, Any]:
    """Flag vague, unmeasurable adjectives and missing observable anchors in a grading rubric."""
    findings: list[dict[str, Any]] = []
    for crit in criteria:
        name = str(crit.get("name", "criterion"))
        levels = crit.get("levels", {})
        flagged_terms: list[str] = []
        missing_numbers = 0
        for lvl, desc in levels.items():
            low = str(desc).lower()
            for term in _VAGUE_TERMS:
                if re.search(rf"\b{re.escape(term)}\b", low):
                    flagged_terms.append(f"{lvl}:{term}")
            if not re.search(r"\d+", low):
                missing_numbers += 1
        findings.append({
            "criterion": name,
            "vague_anchors": flagged_terms,
            "levels_without_quantifiable_threshold": missing_numbers,
            "needs_revision": bool(flagged_terms) or len(levels) < 3,
        })
    return {
        "criteria_count": len(criteria),
        "criteria_needing_revision": sum(1 for f in findings if f["needs_revision"]),
        "findings": findings,
    }
