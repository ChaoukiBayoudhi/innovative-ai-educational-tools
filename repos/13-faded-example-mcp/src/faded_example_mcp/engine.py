"""Backward/forward faded worked-example generator (Renkl & Sweller CLT)."""

from __future__ import annotations

import math
from typing import Any


def recommend_fade_level(prior_mastery: float) -> dict[str, Any]:
    """Map prior mastery (0.0..1.0) to optimal fade level to prevent expertise reversal."""
    m = max(0.0, min(1.0, prior_mastery))
    if m < 0.25:
        return {"level": "L0_full_worked", "fade_ratio": 0.0, "rationale": "Novice: show all steps with self-explanation prompts."}
    if m < 0.45:
        return {"level": "L1_light_fade", "fade_ratio": 0.25, "rationale": "Early acquisition: fade only the final step(s)."}
    if m < 0.65:
        return {"level": "L2_half_fade", "fade_ratio": 0.50, "rationale": "Developing schema: fade half the steps backward."}
    if m < 0.85:
        return {"level": "L3_heavy_fade", "fade_ratio": 0.75, "rationale": "Advanced: leave only the opening scaffold."}
    return {"level": "L4_independent", "fade_ratio": 1.0, "rationale": "Expert: avoid worked examples (expertise reversal effect)."}


def generate_faded_sequence(
    problem_title: str,
    steps: list[str],
    direction: str = "backward",
) -> dict[str, Any]:
    """Generate a 5-stage (L0..L4) faded worked-example sequence from ordered solution steps."""
    n = len(steps)
    if n == 0:
        raise ValueError("steps must contain at least one step.")
    ratios = [0.0, 0.25, 0.50, 0.75, 1.0]
    labels = ["L0_full_worked", "L1_light_fade", "L2_half_fade", "L3_heavy_fade", "L4_independent"]
    stages: list[dict[str, Any]] = []

    for label, ratio in zip(labels, ratios):
        num_blank = int(math.ceil(n * ratio)) if ratio > 0 else 0
        if ratio == 1.0:
            num_blank = n
        if direction == "forward":
            blank_indices = set(range(num_blank))
        else:
            blank_indices = set(range(n - num_blank, n))

        rendered_steps = []
        for idx, text in enumerate(steps):
            if idx in blank_indices:
                rendered_steps.append({
                    "step": idx + 1,
                    "hidden": True,
                    "prompt": f"Step {idx + 1}: [Complete this step]",
                    "answer_key": text,
                })
            else:
                rendered_steps.append({
                    "step": idx + 1,
                    "hidden": False,
                    "prompt": f"Step {idx + 1}: {text}",
                    "answer_key": text,
                })
        stages.append({
            "level": label,
            "fade_ratio": ratio,
            "shown_count": n - len(blank_indices),
            "blank_count": len(blank_indices),
            "steps": rendered_steps,
        })

    return {
        "problem_title": problem_title,
        "direction": direction,
        "total_steps": n,
        "stages": stages,
    }
