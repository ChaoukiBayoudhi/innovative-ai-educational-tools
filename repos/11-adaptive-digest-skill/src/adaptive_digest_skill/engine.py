"""Generate error-driven asymmetric study digests from learner/cohort failure logs."""

from __future__ import annotations

from typing import Any


def build_asymmetric_digest(
    topics: list[dict[str, Any]],
    error_logs: list[dict[str, Any]],
    mastery_threshold: float = 0.80,
    weak_threshold: float = 0.60,
) -> dict[str, Any]:
    """Compress mastered topics to 1-line anchors and expand weak areas based on real errors."""
    stats: dict[str, dict[str, Any]] = {}
    for log in error_logs:
        t = str(log["topic"])
        s = stats.setdefault(t, {"attempts": 0, "errors": 0, "misconceptions": []})
        s["attempts"] += 1
        if not bool(log.get("correct", True)):
            s["errors"] += 1
            misc = str(log.get("misconception", "")).strip()
            if misc:
                s["misconceptions"].append(misc)

    compressed: list[dict[str, Any]] = []
    review: list[dict[str, Any]] = []
    expanded: list[dict[str, Any]] = []
    md_lines = ["# Adaptive Asymmetric Study Digest", ""]

    for item in topics:
        tid = str(item["topic"])
        one_liner = str(item.get("anchor", item.get("summary", ""))).strip()
        contrast = str(item.get("contrast", "")).strip()
        counterexample = str(item.get("counterexample", "")).strip()
        trap = str(item.get("exam_trap", "")).strip()

        st = stats.get(tid, {"attempts": 0, "errors": 0, "misconceptions": []})
        accuracy = ((st["attempts"] - st["errors"]) / st["attempts"]) if st["attempts"] > 0 else 0.70

        if accuracy >= mastery_threshold:
            entry = {"topic": tid, "accuracy": round(accuracy, 3), "tier": "mastered", "anchor": one_liner}
            compressed.append(entry)
        elif accuracy <= weak_threshold:
            entry = {
                "topic": tid,
                "accuracy": round(accuracy, 3),
                "tier": "weak_expanded",
                "anchor": one_liner,
                "contrast": contrast or f"Compare {tid} against the closest confusable concept.",
                "counterexample": counterexample or f"Find a minimal case where naive {tid} fails.",
                "exam_trap": trap or f"Check boundary conditions and assumptions for {tid}.",
                "observed_misconceptions": sorted(set(st["misconceptions"])),
            }
            expanded.append(entry)
        else:
            entry = {
                "topic": tid,
                "accuracy": round(accuracy, 3),
                "tier": "developing",
                "anchor": one_liner,
                "observed_misconceptions": sorted(set(st["misconceptions"])),
            }
            review.append(entry)

    if expanded:
        md_lines.extend(["## Priority Deep-Dive (Weak Topics)", ""])
        for e in expanded:
            md_lines.append(f"### {e['topic']} ({e['accuracy']*100:.0f}% accuracy)")
            md_lines.append(f"- **Core anchor**: {e['anchor']}")
            md_lines.append(f"- **Contrast**: {e['contrast']}")
            md_lines.append(f"- **Counterexample**: {e['counterexample']}")
            md_lines.append(f"- **Exam trap**: {e['exam_trap']}")
            if e["observed_misconceptions"]:
                md_lines.append(f"- **Repeated misconceptions**: {', '.join(e['observed_misconceptions'])}")
            md_lines.append("")

    if review:
        md_lines.extend(["## Quick Reinforcement", ""])
        for r in review:
            md_lines.append(f"- **{r['topic']}** ({r['accuracy']*100:.0f}%): {r['anchor']}")
        md_lines.append("")

    if compressed:
        md_lines.extend(["## Mastered (1-Line Anchors)", ""])
        for c in compressed:
            md_lines.append(f"- **{c['topic']}** ({c['accuracy']*100:.0f}%): {c['anchor']}")

    return {
        "counts": {
            "mastered": len(compressed),
            "developing": len(review),
            "weak_expanded": len(expanded),
        },
        "weak_expanded": expanded,
        "developing": review,
        "mastered_anchors": compressed,
        "markdown_digest": "\n".join(md_lines),
    }
