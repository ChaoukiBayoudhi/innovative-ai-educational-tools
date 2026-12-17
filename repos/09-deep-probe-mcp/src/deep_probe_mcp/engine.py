"""Perturbation generator and 2D mastery vector tracker (Surface Recall vs. Transfer Depth)."""

from __future__ import annotations

from typing import Any

_OPERATORS: list[tuple[str, str, str]] = [
    ("remove_constraint", "analyze", "What breaks in {concept} if constraint '{constraint}' is completely removed?"),
    ("scale_1000x", "evaluate", "Suppose input or traffic for {concept} grows 1000x. Which component bottlenecks first, and how would you redesign it?"),
    ("invert_assumption", "evaluate", "If assumption '{assumption}' is inverted, does {concept} still hold? Give a concrete counterexample."),
    ("adversarial_input", "analyze", "Construct the smallest adversarial input that forces {concept} into its worst-case behavior."),
    ("compose_system", "create", "How would you combine {concept} with observability and rollback guarantees in a production system?"),
]


def generate_perturbations(
    concept: str,
    constraint: str = "bounded memory / fixed budget",
    assumption: str = "inputs are i.i.d. and stationary",
    max_probes: int = 5,
) -> dict[str, Any]:
    """Generate higher-order Bloom (Analyze/Evaluate/Create) perturbation prompts for a concept."""
    probes = [
        {
            "probe_id": f"P{idx}",
            "operator": op,
            "bloom_level": bloom,
            "prompt": tpl.format(concept=concept, constraint=constraint, assumption=assumption),
        }
        for idx, (op, bloom, tpl) in enumerate(_OPERATORS[:max_probes], start=1)
    ]
    return {"concept": concept, "probe_count": len(probes), "probes": probes}


def compute_mastery_vector(records: list[dict[str, Any]]) -> dict[str, Any]:
    """Compute 2D mastery vector per concept: surface_recall (0..1) vs. transfer_depth (0..1)."""
    by_concept: dict[str, dict[str, list[float]]] = {}
    for rec in records:
        concept = str(rec["concept"])
        kind = str(rec.get("kind", "recall")).lower()  # recall | transfer
        score = max(0.0, min(1.0, float(rec.get("score", 0.0))))
        bucket = by_concept.setdefault(concept, {"recall": [], "transfer": []})
        if kind == "transfer":
            bucket["transfer"].append(score)
        else:
            bucket["recall"].append(score)

    vectors: list[dict[str, Any]] = []
    for concept, data in sorted(by_concept.items()):
        r_avg = sum(data["recall"]) / len(data["recall"]) if data["recall"] else 0.0
        t_avg = sum(data["transfer"]) / len(data["transfer"]) if data["transfer"] else 0.0
        gap = r_avg - t_avg
        if r_avg >= 0.7 and t_avg >= 0.7:
            quadrant = "deep_mastery"
        elif r_avg >= 0.7 and t_avg < 0.5:
            quadrant = "fragile_recall"
        elif r_avg < 0.5 and t_avg < 0.5:
            quadrant = "novice_gap"
        else:
            quadrant = "developing_transfer"
        vectors.append({
            "concept": concept,
            "surface_recall": round(r_avg, 3),
            "transfer_depth": round(t_avg, 3),
            "recall_transfer_gap": round(gap, 3),
            "quadrant": quadrant,
            "samples": {"recall": len(data["recall"]), "transfer": len(data["transfer"])},
        })
    return {"concept_count": len(vectors), "vectors": vectors}
