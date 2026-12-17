import sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from exam_lens_mcp.engine import analyze_coverage_heatmap

class TestExamLens(unittest.TestCase):
    def test_heatmap_flags_all_gap_types(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "ch01_lecture.tex").write_text(
                "% @concept: aligned-topic\n% @concept: lecture-only\n% @concept: no-lab-topic\n",
                encoding="utf-8",
            )
            (root / "lab01.py").write_text("# @uses: aligned-topic\n", encoding="utf-8")
            (root / "final_exam.md").write_text(
                "<!-- @assesses: aligned-topic, no-lab-topic, surprise-exam-topic -->\n",
                encoding="utf-8",
            )
            res = analyze_coverage_heatmap(root)
            self.assertEqual(res["taught_never_tested"], ["lecture-only"])
            self.assertEqual(res["tested_never_practiced"], ["no-lab-topic"])
            self.assertEqual(res["tested_never_taught"], ["surprise-exam-topic"])
            self.assertAlmostEqual(res["alignment_score"], 0.25, places=3)


    def test_empty_course_dir(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            res = analyze_coverage_heatmap(tmp)
            self.assertEqual(res["taught_never_tested"], [])
            self.assertEqual(res["tested_never_taught"], [])

    def test_perfect_alignment(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "lec.tex").write_text("% @concept: only\n", encoding="utf-8")
            (root / "lab.py").write_text("# @uses: only\n", encoding="utf-8")
            (root / "exam.md").write_text("<!-- @assesses: only -->\n", encoding="utf-8")
            res = analyze_coverage_heatmap(root)
            self.assertEqual(res["taught_never_tested"], [])
            self.assertEqual(res["tested_never_practiced"], [])
            self.assertEqual(res["tested_never_taught"], [])
            self.assertGreaterEqual(res["alignment_score"], 0.99)

    def test_malformed_markers_ignored(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "x.md").write_text("no markers here\n", encoding="utf-8")
            res = analyze_coverage_heatmap(root)
            self.assertIn("alignment_score", res)

if __name__ == "__main__":
    unittest.main()
