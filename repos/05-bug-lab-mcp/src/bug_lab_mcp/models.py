"""Data models for bug-lab-mcp."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass(frozen=True)
class FaultSpec:
    """Deterministic, pedagogically targeted fault specification."""

    fault_id: str
    category: str  # off_by_one | sql_injection | n_plus_one | race_condition | mutable_default | custom
    learning_objective: str
    target_file: str
    search_text: str
    replace_text: str
    expected_failing_tests: list[str] = field(default_factory=list)
    hint: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class FaultVerificationResult:
    """Outcome of verifying a single injected fault against the project test suite."""

    fault_id: str
    category: str
    learning_objective: str
    target_file: str
    applied: bool
    baseline_passed: bool
    failing_tests: list[str]
    expected_failing_tests: list[str]
    unexpected_failures: list[str]
    missed_expected_failures: list[str]
    isolated: bool  # True iff it fails ONLY on expected_failing_tests (and >=1 failed)
    restore_passed: bool
    unified_diff: str
    hint: str = ""
    error: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class FaultLabReport:
    """Complete verification report for a fault-injection lab build."""

    project_dir: str
    test_file: str
    baseline_passed: bool
    total_faults: int
    isolated_faults: int
    results: list[FaultVerificationResult] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "project_dir": self.project_dir,
            "test_file": self.test_file,
            "baseline_passed": self.baseline_passed,
            "total_faults": self.total_faults,
            "isolated_faults": self.isolated_faults,
            "all_isolated": self.baseline_passed and self.total_faults > 0 and self.isolated_faults == self.total_faults,
            "results": [r.to_dict() for r in self.results],
        }
