"""Data models for lab-forge-mcp."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass(frozen=True)
class MutantResult:
    """One misconception-targeted AST mutant and its test-suite outcome."""

    id: str
    category: str  # off_by_one | comparison_flip | operator_swap | logic_flip | init_error | sign_flip
    misconception: str
    line_no: int
    before: str
    after: str
    status: str  # killed | survived | timeout | syntax_skip
    output_excerpt: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class ScaffoldResult:
    """Calibrated starter code generated from a reference Python solution."""

    source_file: str
    difficulty: str  # guided | medium | open
    functions_scaffolded: list[str]
    todo_count: int
    starter_code: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class AiResistanceReport:
    """AI-resistance audit of a lab prompt and optional reference solution."""

    resistance_score: int  # 0 (trivially copy-pasteable) .. 100 (strongly AI-resistant)
    copy_paste_risk: str  # high | medium | low
    triviality_signals: list[str] = field(default_factory=list)
    resistance_signals: list[str] = field(default_factory=list)
    redesign_proposals: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class MutationAuditReport:
    """Summary of running misconception mutants against the lab's test suite."""

    solution_file: str
    test_file: str
    baseline_passed: bool
    baseline_output: str
    total_mutants: int
    killed_mutants: int
    survived_mutants: int
    mutation_score: float  # 0.0 .. 1.0
    mutants: list[MutantResult] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "solution_file": self.solution_file,
            "test_file": self.test_file,
            "baseline_passed": self.baseline_passed,
            "baseline_output": self.baseline_output,
            "total_mutants": self.total_mutants,
            "killed_mutants": self.killed_mutants,
            "survived_mutants": self.survived_mutants,
            "mutation_score": round(self.mutation_score, 3),
            "mutants": [m.to_dict() for m in self.mutants],
        }
