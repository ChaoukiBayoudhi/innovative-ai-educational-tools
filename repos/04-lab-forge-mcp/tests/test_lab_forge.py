"""Unit tests for lab-forge-mcp."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

SRC_DIR = Path(__file__).resolve().parents[1] / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from lab_forge_mcp.cli import main as cli_main  # noqa: E402
from lab_forge_mcp.engine import (  # noqa: E402
    audit_ai_resistance,
    generate_scaffold,
    run_mutation_audit,
)

SAMPLE_LAB = Path(__file__).resolve().parents[1] / "examples" / "sample_lab"
SOL = SAMPLE_LAB / "solution.py"
TST = SAMPLE_LAB / "test_solution.py"
PROMPT = SAMPLE_LAB / "lab_prompt.md"


class TestLabForge(unittest.TestCase):
    def test_scaffold_preserves_contract_and_docstrings(self) -> None:
        guided = generate_scaffold(SOL, difficulty="guided")
        self.assertNotIn("_is_expired", guided.functions_scaffolded)
        self.assertIn("allow_request", guided.functions_scaffolded)
        self.assertIn("NotImplementedError", guided.starter_code)
        self.assertIn("sliding", guided.starter_code)

        medium = generate_scaffold(SOL, difficulty="medium")
        self.assertIn("_is_expired", medium.functions_scaffolded)
        self.assertEqual(medium.todo_count, 3)

    def test_mutation_audit_runs_and_kills_misconceptions(self) -> None:
        report = run_mutation_audit(SOL, TST, max_mutants=10, timeout_sec=5)
        self.assertTrue(report.baseline_passed)
        self.assertGreaterEqual(report.total_mutants, 3)
        self.assertEqual(report.killed_mutants, report.total_mutants)
        self.assertEqual(report.mutation_score, 1.0)

    def test_ai_resistance_flags_textbook_and_rewards_hard_tasks(self) -> None:
        weak = audit_ai_resistance(PROMPT.read_text(encoding="utf-8"))
        self.assertEqual(weak.copy_paste_risk, "high")
        self.assertTrue(any("binary search" in s for s in weak.triviality_signals))
        self.assertGreaterEqual(len(weak.redesign_proposals), 3)

        strong_prompt = (
            "Debug the failing multi-file rate limiter using the attached runtime stack trace. "
            "Justify the trade-off between sliding-window accuracy and memory latency, "
            "write adversarial unit tests for boundary invariants, and prepare for a live viva "
            "perturbation ('what breaks if the clock jumps backward?')."
        )
        strong = audit_ai_resistance(strong_prompt, solution_path=SOL)
        self.assertEqual(strong.copy_paste_risk, "low")
        self.assertGreaterEqual(strong.resistance_score, 75)

    def test_cli_exit_zero(self) -> None:
        rc = cli_main(["ai-audit", str(PROMPT)])
        self.assertEqual(rc, 0)


if __name__ == "__main__":
    unittest.main()
