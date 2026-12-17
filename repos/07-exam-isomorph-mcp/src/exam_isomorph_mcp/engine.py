"""Core isomorphic exam variant generator and exact rational fairness verifier."""

from __future__ import annotations

import json
import random
from fractions import Fraction
from typing import Any

from .models import ExamVariant, IsomorphismReport

TEMPLATES: list[dict[str, str]] = [
    {
        "template_id": "linear_system_2x2",
        "description": "Solve a 2x2 linear system with guaranteed integer solution and bounded determinant.",
        "steps": "4",
    },
    {
        "template_id": "quadratic_roots",
        "description": "Find the distinct integer roots of a monic quadratic equation.",
        "steps": "3",
    },
    {
        "template_id": "gradient_step_1d",
        "description": "Perform 2 gradient descent steps on f(w) = a*w^2 + b*w with exact terminating decimals.",
        "steps": "4",
    },
    {
        "template_id": "bayes_posterior",
        "description": "Compute Bayes posterior probability P(D | +) with exact clean percentage/fraction.",
        "steps": "3",
    },
]


def list_templates() -> list[dict[str, str]]:
    return list(TEMPLATES)


def _gen_linear_system(rng: random.Random, vid: str) -> ExamVariant:
    for _ in range(500):
        x = rng.choice([-4, -3, -2, -1, 1, 2, 3, 4])
        y = rng.choice([-4, -3, -2, -1, 1, 2, 3, 4])
        a = rng.choice([-3, -2, 1, 2, 3])
        b = rng.choice([-3, -2, -1, 1, 2, 3])
        d = rng.choice([-3, -2, 1, 2, 3])
        e = rng.choice([-3, -2, -1, 1, 2, 3])
        det = a * e - b * d
        if 2 <= abs(det) <= 10:
            c = a * x + b * y
            f = d * x + e * y
            prompt = f"Solve the linear system: {a}x + ({b})y = {c};  {d}x + ({e})y = {f}."
            return ExamVariant(
                variant_id=vid,
                template_id="linear_system_2x2",
                params={"a": a, "b": b, "c": c, "d": d, "e": e, "f": f, "det": det},
                prompt=prompt,
                solution={"x": x, "y": y},
                step_count=4,
                max_denominator=1,
                complexity_score=float(abs(a) + abs(b) + abs(d) + abs(e)),
            )
    raise RuntimeError("Could not sample valid linear_system_2x2 variant.")


def _gen_quadratic(rng: random.Random, vid: str) -> ExamVariant:
    for _ in range(500):
        r1 = rng.choice([-6, -5, -4, -3, -2, -1, 1, 2, 3, 4, 5, 6])
        r2 = rng.choice([-6, -5, -4, -3, -2, -1, 1, 2, 3, 4, 5, 6])
        if r1 == r2:
            continue
        b = -(r1 + r2)
        c = r1 * r2
        disc = b * b - 4 * c
        if disc > 0 and b != 0:
            roots = sorted([r1, r2])
            prompt = f"Find all real roots of x^2 + ({b})x + ({c}) = 0."
            return ExamVariant(
                variant_id=vid,
                template_id="quadratic_roots",
                params={"b": b, "c": c, "discriminant": disc},
                prompt=prompt,
                solution={"roots": roots},
                step_count=3,
                max_denominator=1,
                complexity_score=float(abs(b) + abs(c) / 10.0),
            )
    raise RuntimeError("Could not sample valid quadratic_roots variant.")


def _gen_gradient_step(rng: random.Random, vid: str) -> ExamVariant:
    a = rng.choice([1, 2])
    b = rng.choice([-4, -2, 2, 4])
    w0 = rng.choice([-6, -4, 4, 6])
    lr = Fraction(rng.choice([(1, 4), (1, 2), (1, 8)])[0], rng.choice([4, 8]))
    # Compute exact 2-step trajectory with Fraction
    w = Fraction(w0)
    steps: list[dict[str, str]] = []
    for t in range(1, 3):
        grad = 2 * a * w + b
        w_next = w - lr * grad
        steps.append({"step": str(t), "w_prev": str(w), "grad": str(grad), "w_next": str(w_next)})
        w = w_next
    max_den = max(Fraction(s["w_next"]).denominator for s in steps)
    prompt = (
        f"Perform 2 steps of gradient descent on f(w) = {a}w^2 + ({b})w "
        f"starting at w_0 = {w0} with learning rate eta = {lr}."
    )
    return ExamVariant(
        variant_id=vid,
        template_id="gradient_step_1d",
        params={"a": a, "b": b, "w0": w0, "eta": str(lr)},
        prompt=prompt,
        solution={"w1": steps[0]["w_next"], "w2": steps[1]["w_next"], "trace": steps},
        step_count=4,
        max_denominator=max_den,
        complexity_score=float(a + abs(b) / 2 + abs(w0) / 2),
    )


def _gen_bayes(rng: random.Random, vid: str) -> ExamVariant:
    # Choose clean integer counts so numerator/denominator are small exact fractions
    for _ in range(500):
        pop = 1000
        prev_num = rng.choice([10, 20, 40, 50, 100])
        sens = rng.choice([Fraction(8, 10), Fraction(9, 10), Fraction(3, 4)])
        fpr = rng.choice([Fraction(1, 20), Fraction(1, 10), Fraction(1, 5)])
        prev = Fraction(prev_num, pop)
        tp = prev * sens
        fp = (1 - prev) * fpr
        posterior = tp / (tp + fp)
        if posterior.denominator <= 50:
            prompt = (
                f"A condition has prevalence {prev} ({float(prev)*100:.1f}%). "
                f"A test has sensitivity {sens} and false-positive rate {fpr}. "
                f"Compute P(condition | positive test) as an exact reduced fraction."
            )
            return ExamVariant(
                variant_id=vid,
                template_id="bayes_posterior",
                params={"prevalence": str(prev), "sensitivity": str(sens), "fpr": str(fpr)},
                prompt=prompt,
                solution={"posterior_fraction": str(posterior), "posterior_decimal": round(float(posterior), 4)},
                step_count=3,
                max_denominator=posterior.denominator,
                complexity_score=float(posterior.denominator / 10.0),
            )
    raise RuntimeError("Could not sample valid bayes_posterior variant.")


_GENERATORS = {
    "linear_system_2x2": _gen_linear_system,
    "quadratic_roots": _gen_quadratic,
    "gradient_step_1d": _gen_gradient_step,
    "bayes_posterior": _gen_bayes,
}


def generate_and_verify_variants(
    template_id: str,
    count: int = 3,
    seed: int = 42,
    max_denominator: int = 64,
) -> IsomorphismReport:
    """Generate `count` unique isomorphic variants and verify fairness checks."""
    if template_id not in _GENERATORS:
        raise ValueError(f"Unknown template '{template_id}'. Valid: {sorted(_GENERATORS)}")
    if count < 1 or count > 26:
        raise ValueError("count must be between 1 and 26.")

    rng = random.Random(seed)
    gen = _GENERATORS[template_id]
    variants: list[ExamVariant] = []
    seen_prompts: set[str] = set()

    for idx in range(count):
        vid = chr(ord("A") + idx)
        candidate = gen(rng, vid)
        attempts = 0
        while candidate.prompt in seen_prompts and attempts < 50:
            candidate = gen(rng, vid)
            attempts += 1
        seen_prompts.add(candidate.prompt)
        variants.append(candidate)

    return verify_variants(variants, template_id=template_id, seed=seed, max_denominator=max_denominator)


def verify_variants(
    variants: list[ExamVariant],
    template_id: str = "custom",
    seed: int = 0,
    max_denominator: int = 64,
) -> IsomorphismReport:
    """Verify structural isomorphism and fairness guarantees across exam variants."""
    issues: list[str] = []
    step_counts = {v.step_count for v in variants}
    same_step_count = len(step_counts) == 1
    if not same_step_count:
        issues.append(f"unequal_step_counts:{sorted(step_counts)}")

    unique_prompts = len({v.prompt for v in variants}) == len(variants)
    if not unique_prompts:
        issues.append("duplicate_variant_prompts")

    clean_numbers = all(v.max_denominator <= max_denominator for v in variants)
    if not clean_numbers:
        bad = [v.variant_id for v in variants if v.max_denominator > max_denominator]
        issues.append(f"ugly_fractions_exceeding_max_den_{max_denominator}:{bad}")

    scores = [v.complexity_score for v in variants if v.complexity_score > 0]
    balanced_complexity = True
    if len(scores) >= 2:
        ratio = max(scores) / min(scores)
        if ratio > 3.5:
            balanced_complexity = False
            issues.append(f"complexity_spread_high:{ratio:.2f}x")

    checks = {
        "same_step_count": same_step_count,
        "unique_prompts": unique_prompts,
        "clean_numbers": clean_numbers,
        "balanced_complexity": balanced_complexity,
    }
    return IsomorphismReport(
        template_id=template_id,
        seed=seed,
        variant_count=len(variants),
        isomorphic=all(checks.values()),
        checks=checks,
        issues=issues,
        variants=variants,
    )


def export_variants_latex(report: IsomorphismReport) -> str:
    """Export verified isomorphic exam variants as ready-to-compile LaTeX sections."""
    lines = [f"% Generated by exam-isomorph-mcp | template={report.template_id} | seed={report.seed}"]
    for v in report.variants:
        lines.extend(
            [
                f"\\section*{{Variant {v.variant_id}}}",
                v.prompt,
                f"% Answer key (Variant {v.variant_id}): {json.dumps(v.solution)}",
                "",
            ]
        )
    return "\n".join(lines)
