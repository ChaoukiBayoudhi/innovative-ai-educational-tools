from __future__ import annotations

import re
from typing import Any


def generate_transfer_prompts(
    principle: str,
    domain_a: str,
    domain_b: str,
    entity_a: str = "the key structure",
    count: int = 4,
) -> dict[str, Any]:
    """Generate far-transfer prompts linking a principle across two domains."""
    if count < 1:
        raise ValueError("count must be >= 1")
    if not principle.strip():
        raise ValueError("principle must be non-empty")

    templates = [
        (
            f"In {domain_b}, identify {entity_a} that illustrates '{principle}' "
            f"the same way it appears in {domain_a}. Explain the mapping."
        ),
        (
            f"Compare how '{principle}' resolves a constraint in {domain_a} versus {domain_b}. "
            f"Use {entity_a} as your focal example."
        ),
        (
            f"Suppose a learner mastered '{principle}' using {entity_a} in {domain_a}. "
            f"What misconception might appear when they apply it in {domain_b}?"
        ),
        (
            f"Design a short activity that transfers '{principle}' from {domain_a} to {domain_b}, "
            f"anchored on {entity_a}."
        ),
        (
            f"Evaluate whether '{principle}' in {domain_b} requires adapting the {domain_a} notion of {entity_a}."
        ),
    ]
    prompts = templates[:count] if count <= len(templates) else templates + [
        f"Additional transfer prompt {i + 1}: apply '{principle}' from {domain_a} to {domain_b}."
        for i in range(count - len(templates))
    ]
    return {
        "principle": principle,
        "domain_a": domain_a,
        "domain_b": domain_b,
        "entity_a": entity_a,
        "prompt_count": len(prompts),
        "prompts": prompts,
    }


def verify_transfer_answer(
    answer: str,
    domain_a: str,
    domain_b: str,
    principle: str,
    min_chars: int = 40,
) -> dict[str, Any]:
    """Check that a learner answer references both domains and the principle."""
    if min_chars < 1:
        raise ValueError("min_chars must be >= 1")
    text = answer.strip()
    checks = {
        "min_length": len(text) >= min_chars,
        "mentions_domain_a": domain_a.lower() in text.lower(),
        "mentions_domain_b": domain_b.lower() in text.lower(),
        "mentions_principle": principle.lower() in text.lower(),
        "has_explanation_cue": bool(
            re.search(r"\b(because|therefore|maps|similar|different|transfer|analogy)\b", text, re.I)
        ),
    }
    passed = all(checks.values())
    missing = [k for k, v in checks.items() if not v]
    return {
        "checks": checks,
        "missing": missing,
        "verified": passed,
        "char_count": len(text),
    }