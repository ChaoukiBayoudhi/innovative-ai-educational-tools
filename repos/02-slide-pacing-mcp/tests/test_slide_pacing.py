"""Unit tests for slide-pacing-mcp."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

SRC_DIR = Path(__file__).resolve().parents[1] / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from slide_pacing_mcp.cli import main as cli_main  # noqa: E402
from slide_pacing_mcp.engine import analyze_deck, export_report  # noqa: E402

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


class TestSlidePacing(unittest.TestCase):
    def test_beamer_overload_and_suggestions(self) -> None:
        report = analyze_deck(EXAMPLES / "sample_deck.tex", target_minutes=15.0)
        self.assertEqual(report.format, "beamer")
        self.assertEqual(report.slide_count, 7)
        self.assertGreaterEqual(report.overload_count, 1)

        # Slide 3 should flag dense equations + bullet wall
        s3 = report.slides[2]
        self.assertIn("dense_equations", s3.flags)
        self.assertIn("bullet_wall", s3.flags)
        self.assertEqual(s3.severity, "overload")

        # Slide 4 should detect dense code
        s4 = report.slides[3]
        self.assertGreaterEqual(s4.code_lines, 15)
        self.assertIn("dense_code", s4.flags)

        # Consecutive heavy/overload slides (3-4) trigger a drop-off zone
        self.assertTrue(any(z.reason == "consecutive_high_load" for z in report.drop_off_zones))
        self.assertGreaterEqual(len(report.split_suggestions), 2)

    def test_markdown_deck_and_exports(self) -> None:
        report = analyze_deck(EXAMPLES / "sample_deck.md", target_minutes=10.0)
        self.assertEqual(report.format, "markdown")
        self.assertEqual(report.slide_count, 4)
        self.assertGreaterEqual(report.example_or_exercise_slides, 1)

        md_out = export_report(report, "markdown")
        self.assertIn("# Pacing & Cognitive Load Report", md_out)

        js_out = json.loads(export_report(report, "json"))
        self.assertEqual(js_out["slide_count"], 4)

        csv_out = export_report(report, "csv")
        self.assertIn("load_score", csv_out)
        self.assertEqual(len(csv_out.strip().splitlines()), 5)

    def test_new_terms_deduplicated_across_slides(self) -> None:
        report = analyze_deck(EXAMPLES / "sample_deck.md", target_minutes=10.0)
        all_new = [t.lower() for s in report.slides for t in s.new_terms]
        self.assertEqual(len(all_new), len(set(all_new)))

    def test_cli_exit_zero(self) -> None:
        rc = cli_main(["analyze", str(EXAMPLES / "sample_deck.tex"), "--format", "json"])
        self.assertEqual(rc, 0)


if __name__ == "__main__":
    unittest.main()
