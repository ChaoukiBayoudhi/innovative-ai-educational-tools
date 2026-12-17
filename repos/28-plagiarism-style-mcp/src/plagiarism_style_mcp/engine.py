from __future__ import annotations

import re
from typing import Any

DISCLAIMER = (
    "Advisory stylometric / n-gram signal only — not proof of misconduct. "
    "Follow institutional academic integrity procedures."
)


def _stylometry_features(text: str) -> dict[str, float]:
    words = re.findall(r"[A-Za-z']+", text)
    sents = re.split(r"[.!?]+", text)
    sents = [s.strip() for s in sents if s.strip()]
    chars = len(text)
    avg_word = (sum(len(w) for w in words) / len(words)) if words else 0.0
    avg_sent = (sum(len(s.split()) for s in sents) / len(sents)) if sents else 0.0
    punct = sum(text.count(p) for p in ",;:()")
    punct_ratio = punct / chars if chars else 0.0
    return {
        "avg_word_len": round(avg_word, 4),
        "avg_sentence_words": round(avg_sent, 4),
        "punct_ratio": round(punct_ratio, 4),
        "char_count": float(chars),
    }


def _feature_distance(a: dict[str, float], b: dict[str, float]) -> float:
    keys = ("avg_word_len", "avg_sentence_words", "punct_ratio")
    diffs = [abs(a[k] - b[k]) for k in keys]
    return sum(diffs) / len(diffs)


def compare_draft_snapshots(
    snapshots: list[dict[str, Any]],
    shift_threshold: float = 0.35,
) -> dict[str, Any]:
    """Compare ordered draft snapshots for stylometric shifts."""
    if len(snapshots) < 2:
        raise ValueError("snapshots must contain at least 2 entries")

    rows: list[dict[str, Any]] = []
    feats: list[dict[str, float]] = []
    for snap in snapshots:
        text = str(snap.get("text", ""))
        label = str(snap.get("id", snap.get("timestamp", len(feats))))
        f = _stylometry_features(text)
        feats.append(f)
        rows.append({"id": label, "features": f})

    shifts: list[dict[str, Any]] = []
    for i in range(1, len(feats)):
        dist = _feature_distance(feats[i - 1], feats[i])
        flagged = dist >= shift_threshold
        shifts.append(
            {
                "from": rows[i - 1]["id"],
                "to": rows[i]["id"],
                "distance": round(dist, 4),
                "style_shift_suspect": flagged,
            }
        )

    return {
        "disclaimer": DISCLAIMER,
        "shift_threshold": shift_threshold,
        "snapshots": rows,
        "pairwise_shifts": shifts,
        "suspect_shift_count": sum(1 for s in shifts if s["style_shift_suspect"]),
    }


def pairwise_overlap(text_a: str, text_b: str, n: int = 5) -> dict[str, Any]:
    """Character n-gram Jaccard similarity between two texts."""
    if n < 2:
        raise ValueError("n must be >= 2")

    def ngrams(t: str) -> set[str]:
        t = re.sub(r"\s+", " ", t.strip().lower())
        if len(t) < n:
            return {t} if t else set()
        return {t[i : i + n] for i in range(len(t) - n + 1)}

    ga, gb = ngrams(text_a), ngrams(text_b)
    union = ga | gb
    inter = ga & gb
    jaccard = len(inter) / len(union) if union else 0.0
    return {
        "disclaimer": DISCLAIMER,
        "n": n,
        "jaccard": round(jaccard, 4),
        "ngrams_a": len(ga),
        "ngrams_b": len(gb),
        "shared_ngrams": len(inter),
        "high_overlap": jaccard >= 0.5,
    }