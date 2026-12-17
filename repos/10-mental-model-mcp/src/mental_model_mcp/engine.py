"""Extract causal edges from natural-language explanations and run structural graph diff."""

from __future__ import annotations

import re
from typing import Any

_ARROW_RE = re.compile(r"([A-Za-z0-9_\- ]{2,40})\s*(?:->|→|causes|leads to|triggers|produces|feeds into|enables)\s*([A-Za-z0-9_\- ]{2,40})", re.IGNORECASE)


def _norm(node: str) -> str:
    cleaned = re.sub(r"\b(the|a|an|this|that|our|their)\b", "", node.strip().lower())
    cleaned = re.sub(r"[^a-z0-9_\-\s]", "", cleaned)
    return re.sub(r"\s+", " ", cleaned).strip()


def extract_causal_graph(text: str) -> list[tuple[str, str]]:
    """Extract unique normalized (cause, effect) directed edges from text or edge notation."""
    edges: list[tuple[str, str]] = []
    seen: set[tuple[str, str]] = set()
    for line in re.split(r"[.;\n]+", text):
        for m in _ARROW_RE.finditer(line):
            src = _norm(m.group(1))
            dst = _norm(m.group(2))
            if src and dst and src != dst and (src, dst) not in seen:
                seen.add((src, dst))
                edges.append((src, dst))
    return edges


def diff_mental_models(
    reference_edges: list[list[str]] | list[tuple[str, str]],
    learner_text_or_edges: str | list[list[str]] | list[tuple[str, str]],
) -> dict[str, Any]:
    """Compare a learner's causal graph against the instructor's reference DAG."""
    ref = {(_norm(a), _norm(b)) for a, b in reference_edges}
    if isinstance(learner_text_or_edges, str):
        lrn = set(extract_causal_graph(learner_text_or_edges))
    else:
        lrn = {(_norm(a), _norm(b)) for a, b in learner_text_or_edges}

    matched = sorted(ref & lrn)
    reversed_edges = sorted((a, b) for (a, b) in ref if (b, a) in lrn and (a, b) not in lrn)
    reversed_lrn_set = {(b, a) for (a, b) in reversed_edges}
    missing = sorted(e for e in (ref - lrn) if e not in {(b, a) for (a, b) in reversed_lrn_set})
    spurious = sorted(e for e in (lrn - ref) if e not in reversed_lrn_set)

    ref_nodes = {x for e in ref for x in e}
    lrn_nodes = {x for e in lrn for x in e}
    precision = len(matched) / len(lrn) if lrn else 0.0
    recall = len(matched) / len(ref) if ref else 0.0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0.0

    mermaid = ["flowchart LR"]
    for a, b in matched:
        mermaid.append(f'  "{a}" -->|ok| "{b}"')
    for a, b in missing:
        mermaid.append(f'  "{a}" -.->|missing| "{b}"')
    for a, b in reversed_edges:
        mermaid.append(f'  "{b}" ==>|reversed| "{a}"')

    return {
        "structural_f1": round(f1, 3),
        "precision": round(precision, 3),
        "recall": round(recall, 3),
        "matched_edges": [list(e) for e in matched],
        "missing_edges": [list(e) for e in missing],
        "reversed_edges": [{"expected": [a, b], "learner_wrote": [b, a]} for a, b in reversed_edges],
        "spurious_edges": [list(e) for e in spurious],
        "missing_concepts": sorted(ref_nodes - lrn_nodes),
        "mermaid_diff": "\n".join(mermaid),
    }
