from __future__ import annotations

import math
from collections import defaultdict
from typing import Any


def calibrate_peer_reviews(
    reviews: list[dict[str, Any]],
    z_threshold: float = 2.0,
) -> dict[str, Any]:
    """Z-score reviewer means and flag outlier scores."""
    if not reviews:
        raise ValueError("reviews must be non-empty")

    by_reviewer: dict[str, list[float]] = defaultdict(list)
    calibrated_rows: list[dict[str, Any]] = []
    for r in reviews:
        reviewer = str(r.get("reviewer_id", ""))
        reviewee = str(r.get("reviewee_id", ""))
        if not reviewer or not reviewee:
            raise ValueError("each review needs reviewer_id and reviewee_id")
        score = float(r.get("score", 0))
        by_reviewer[reviewer].append(score)

    reviewer_stats: dict[str, dict[str, float]] = {}
    for rev, scores in by_reviewer.items():
        mean = sum(scores) / len(scores)
        var = sum((s - mean) ** 2 for s in scores) / len(scores) if len(scores) > 1 else 0.0
        std = math.sqrt(var)
        reviewer_stats[rev] = {"mean": round(mean, 4), "std": round(std, 4), "n": float(len(scores))}

    outliers: list[dict[str, Any]] = []
    for r in reviews:
        reviewer = str(r["reviewer_id"])
        score = float(r["score"])
        stats = reviewer_stats[reviewer]
        std = stats["std"]
        z = 0.0 if std == 0 else (score - stats["mean"]) / std
        flagged = abs(z) >= z_threshold and stats["n"] > 1
        row = {
            "reviewer_id": reviewer,
            "reviewee_id": str(r["reviewee_id"]),
            "score": score,
            "z_score": round(z, 4),
            "outlier": flagged,
        }
        calibrated_rows.append(row)
        if flagged:
            outliers.append(row)

    return {
        "review_count": len(reviews),
        "reviewer_stats": reviewer_stats,
        "z_threshold": z_threshold,
        "outlier_count": len(outliers),
        "outliers": outliers,
        "calibrated": calibrated_rows,
    }


def detect_collusion_rings(
    reviews: list[dict[str, Any]],
    min_reciprocal: int = 2,
    generous_threshold: float | None = None,
) -> dict[str, Any]:
    """Detect pairs/groups with mutual high scores (potential collusion)."""
    if min_reciprocal < 1:
        raise ValueError("min_reciprocal must be >= 1")
    if not reviews:
        return {"rings": [], "suspect_pairs": [], "min_reciprocal": min_reciprocal}

    edges: list[tuple[str, str, float]] = []
    all_scores = [float(r.get("score", 0)) for r in reviews]
    threshold = generous_threshold
    if threshold is None:
        threshold = (sum(all_scores) / len(all_scores)) if all_scores else 0.0

    for r in reviews:
        a = str(r.get("reviewer_id", ""))
        b = str(r.get("reviewee_id", ""))
        if a and b:
            edges.append((a, b, float(r.get("score", 0))))

    by_dir: dict[tuple[str, str], list[float]] = defaultdict(list)
    for a, b, s in edges:
        by_dir[(a, b)].append(s)

    reciprocal: dict[frozenset[str], int] = defaultdict(int)
    suspect_pairs: list[dict[str, Any]] = []
    seen_pairs: set[frozenset[str]] = set()
    for a, b, s_ab in edges:
        for s_ba in by_dir.get((b, a), []):
            if s_ab >= threshold and s_ba >= threshold:
                pair = frozenset((a, b))
                reciprocal[pair] += 1
                if pair not in seen_pairs:
                    seen_pairs.add(pair)
                    suspect_pairs.append(
                        {
                            "members": sorted(pair),
                            "generous_threshold": threshold,
                            "reciprocal_high_events": reciprocal[pair],
                        }
                    )
                else:
                    for sp in suspect_pairs:
                        if frozenset(sp["members"]) == pair:
                            sp["reciprocal_high_events"] = reciprocal[pair]

    rings = [
        {"members": sorted(p), "reciprocal_generous_reviews": c}
        for p, c in reciprocal.items()
        if c >= min_reciprocal
    ]
    rings.sort(key=lambda x: (-x["reciprocal_generous_reviews"], x["members"]))

    return {
        "min_reciprocal": min_reciprocal,
        "generous_threshold": round(threshold, 4),
        "suspect_pair_count": len(suspect_pairs),
        "suspect_pairs": suspect_pairs,
        "rings": rings,
        "ring_count": len(rings),
    }