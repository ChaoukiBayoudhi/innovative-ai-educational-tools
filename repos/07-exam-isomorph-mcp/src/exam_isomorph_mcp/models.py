"""Data models for exam-isomorph-mcp."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass(frozen=True)
class ExamVariant:
    """One verified parametric exam variant."""

    variant_id: str  # e.g. A, B, C
    template_id: str
    params: dict[str, Any]
    prompt: str
    solution: dict[str, Any]
    step_count: int
    max_denominator: int
    complexity_score: float

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class IsomorphismReport:
    """Fairness and structural equivalence verification across generated variants."""

    template_id: str
    seed: int
    variant_count: int
    isomorphic: bool
    checks: dict[str, bool]
    issues: list[str] = field(default_factory=list)
    variants: list[ExamVariant] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "template_id": self.template_id,
            "seed": self.seed,
            "variant_count": self.variant_count,
            "isomorphic": self.isomorphic,
            "checks": self.checks,
            "issues": self.issues,
            "variants": [v.to_dict() for v in self.variants],
        }
