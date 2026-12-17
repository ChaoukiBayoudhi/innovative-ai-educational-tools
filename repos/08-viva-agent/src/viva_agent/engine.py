"""Core engine for submission-aware viva script generation and Illusion-of-Competence scoring."""

from __future__ import annotations

import ast
import re
from pathlib import Path
from typing import Any

_HIGH_SIGNAL_KEYWORDS = (
    ("cache", "caching_and_invalidation", "What happens when the underlying data changes after caching?"),
    ("lock", "concurrency_safety", "Why is this lock needed, and what race condition occurs if it is removed?"),
    ("async", "async_execution", "Which operations actually yield control here, and what blocks the event loop?"),
    ("softmax", "numerical_stability", "Why might softmax overflow on large logits, and how do you stabilize it?"),
    ("regex", "regex_edge_cases", "Give an adversarial input that breaks or catastrophically backtracks this regex."),
    ("sql", "injection_and_binding", "Explain how this query distinguishes code syntax from untrusted user data."),
    ("try", "error_handling", "Why do you catch this exception here instead of letting it propagate?"),
    ("recursion", "termination_and_stack", "What invariant guarantees termination, and what input triggers stack overflow?"),
    ("global", "shared_mutable_state", "Why is shared mutable state used here, and how would you test it in parallel?"),
)

_BUZZWORDS = {
    "scalable", "robust", "efficient", "optimal", "seamless", "synergy", "best practice",
    "industry standard", "modern", "clean", "magic", "automatically", "just works",
    "obviously", "basically", "simply", "ai handles it", "standard approach",
}

_CAUSAL_MARKERS = (
    "because", "therefore", "causes", "prevents", "otherwise", "if we remove",
    "trade-off", "fails when", "complexity", "memory", "invariant", "counterexample",
    "for example", "when input", "o(", "race condition", "overflow", "deadlock",
)


def _extract_code_hotspots(text: str, filename: str) -> list[dict[str, Any]]:
    hotspots: list[dict[str, Any]] = []
    if filename.endswith(".py"):
        try:
            tree = ast.parse(text)
            for node in ast.walk(tree):
                if isinstance(node, ast.FunctionDef):
                    lines = getattr(node, "end_lineno", node.lineno) - node.lineno + 1
                    branches = sum(
                        1 for n in ast.walk(node)
                        if isinstance(n, (ast.If, ast.For, ast.While, ast.Try, ast.With))
                    )
                    if branches >= 2 or lines >= 8:
                        hotspots.append({
                            "line": node.lineno,
                            "target": f"function `{node.name}` ({lines} lines, {branches} control branches)",
                            "category": "control_flow_complexity",
                            "question": (
                                f"Walk through `{node.name}` line by line: which edge case breaks it first, "
                                f"and what is its worst-case time complexity?"
                            ),
                            "follow_up": f"If one branch inside `{node.name}` is removed, what invariant fails?",
                        })
        except SyntaxError:
            pass

    lower = text.lower()
    seen_cats: set[str] = set()
    for line_no, line in enumerate(text.splitlines(), start=1):
        low_line = line.lower()
        for kw, cat, q in _HIGH_SIGNAL_KEYWORDS:
            if kw in low_line and cat not in seen_cats:
                seen_cats.add(cat)
                hotspots.append({
                    "line": line_no,
                    "target": line.strip()[:90],
                    "category": cat,
                    "question": q,
                    "follow_up": "Give one concrete counterexample or failing input to prove your claim.",
                })
    if not hotspots and lower.strip():
        hotspots.append({
            "line": 1,
            "target": "core claim / main logic",
            "category": "conceptual_foundation",
            "question": "Explain the core mechanism of your submission in two causal steps without using buzzwords.",
            "follow_up": "What breaks if your primary assumption is inverted?",
        })
    return hotspots


def generate_viva_script(
    submission_path: str | Path,
    duration_minutes: int = 5,
    max_questions: int = 5,
) -> dict[str, Any]:
    """Generate a targeted oral-defense script aimed at the most copy-paste-prone parts of a submission."""
    path = Path(submission_path).resolve()
    text = path.read_text(encoding="utf-8", errors="replace")
    hotspots = _extract_code_hotspots(text, path.name)[:max_questions]
    sec_per_q = int((duration_minutes * 60) / max(1, len(hotspots)))
    questions = [
        {
            "order": idx,
            "allocated_seconds": sec_per_q,
            "line": h["line"],
            "target": h["target"],
            "category": h["category"],
            "prompt": h["question"],
            "socratic_follow_up": h["follow_up"],
            "rubric_pass_signal": "Gives a concrete causal mechanism and at least one edge case/counterexample.",
        }
        for idx, h in enumerate(hotspots, start=1)
    ]
    return {
        "submission_file": str(path),
        "duration_minutes": duration_minutes,
        "question_count": len(questions),
        "questions": questions,
    }


def evaluate_defense_answer(
    answer_text: str,
    self_confidence: int = 3,
) -> dict[str, Any]:
    """Detect buzzword reliance vs. causal explanation and flag the Illusion of Competence."""
    if not 1 <= self_confidence <= 5:
        raise ValueError("self_confidence must be an integer from 1 to 5.")
    low = answer_text.lower()
    words = re.findall(r"[a-zA-Z0-9_']+", low)
    buzz_hits = [bw for bw in sorted(_BUZZWORDS) if bw in low]
    causal_hits = [cm for cm in _CAUSAL_MARKERS if cm in low]

    causal_score = min(100, len(causal_hits) * 22 + min(24, len(words) // 4) - len(buzz_hits) * 18)
    causal_score = max(0, causal_score)

    if causal_score >= 65:
        depth = "deep_causal"
        probe = "Strong causal reasoning. Escalate: what breaks if scale increases 1000x?"
    elif causal_score >= 35:
        depth = "surface_procedural"
        probe = "Partial explanation. Demand a concrete failing input or counterexample."
    else:
        depth = "shallow_or_buzzword"
        probe = "Reject buzzwords. Ask the student to trace one concrete input step by step without jargon."

    # Illusion of Competence: high confidence (4-5) paired with shallow causal explanation (<50)
    illusion = self_confidence >= 4 and causal_score < 50
    return {
        "self_confidence": self_confidence,
        "word_count": len(words),
        "causal_depth_score": causal_score,
        "understanding_tier": depth,
        "buzzwords_detected": buzz_hits,
        "causal_markers_detected": causal_hits,
        "illusion_of_competence_flag": illusion,
        "next_socratic_probe": probe,
    }
