"""Unit tests for exam-isomorph-mcp."""

from __future__ import annotations

import sys
import unittest
from fractions import Fraction
from pathlib import Path

SRC_DIR = Path(__file__).resolve().parents[1] / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from exam_isomorph_mcp.cli import main as cli_main  # noqa: E402
from exam_isomorph_mcp.engine import (  # noqa: E402
    export_variants_latex,
    generate_and_verify_variants,
    list_templates,
)


class TestExamIsomorph(unittest.TestCase):
    def test_all_templates_generate_isomorphic_variants(self) -> None:
        for tpl in list_templates():
            tid = tpl["template_id"]
            report = generate_and_verify_variants(tid, count=3, seed=101, max_denominator=64)
            self.assertEqual(report.variant_count, 3)
            self.assertTrue(report.checks["same_step_count"], f"{tid}: step count mismatch")
            self.assertTrue(report.checks["unique_prompts"], f"{tid}: duplicate prompts")
            self.assertTrue(report.checks["clean_numbers"], f"{tid}: ugly fractions")

    def test_linear_system_exact_verification(self) -> None:
        report = generate_and_verify_variants("linear_system_2x2", count=4, seed=7)
        self.assertTrue(report.isomorphic)
        for v in report.variants:
            p = v.params
            x, y = v.solution["x"], v.solution["y"]
            self.assertEqual(p["a"] * x + p["b"] * y, p["c"])
            self.assertEqual(p["d"] * x + p["e"] * y, p["f"])

    def test_gradient_step_exact_fractions(self) -> None:
        report = generate_and_verify_variants("gradient_step_1d", count=3, seed=12, max_denominator=64)
        self.assertTrue(report.isomorphic)
        for v in report.variants:
            a, b, w0 = v.params["a"], v.params["b"], Fraction(v.params["w0"])
            eta = Fraction(v.params["eta"])
            w1 = w0 - eta * (2 * a * w0 + b)
            w2 = w1 - eta * (2 * a * w1 + b)
            self.assertEqual(str(w1), v.solution["w1"])
            self.assertEqual(str(w2), v.solution["w2"])

    def test_latex_export_and_cli(self) -> None:
        report = generate_and_verify_variants("quadratic_roots", count=2, seed=5)
        tex = export_variants_latex(report)
        self.assertIn("\\section*{Variant A}", tex)
        self.assertIn("\\section*{Variant B}", tex)
        self.assertEqual(cli_main(["templates"]), 0)


if __name__ == "__main__":
    unittest.main()
