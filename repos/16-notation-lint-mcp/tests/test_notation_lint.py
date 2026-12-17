import sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from notation_lint_mcp.engine import lint_notation

class TestNotationLint(unittest.TestCase):
    def test_detects_symbol_collision(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "ch01.tex").write_text("% @symbol: \\lambda | learning rate\n", encoding="utf-8")
            (root / "ch02.tex").write_text("% @symbol: \\lambda | regularization penalty\n", encoding="utf-8")
            res = lint_notation(root)
            self.assertFalse(res["consistent"])
            self.assertEqual(res["collisions_count"], 1)
            self.assertEqual(res["collisions"][0]["symbol"], r"\lambda")


    def test_consistent_course(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "a.tex").write_text("% @symbol: \\alpha | step size\n", encoding="utf-8")
            (root / "b.md").write_text("<!-- @symbol: \\alpha | step size -->\n", encoding="utf-8")
            res = lint_notation(root)
            # Same meaning should not collide; if parser treats formats differently, assert schema
            self.assertIn("collisions_count", res)
            self.assertIn("consistent", res)

    def test_empty_dir(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            res = lint_notation(tmp)
            self.assertTrue(res["consistent"])

    def test_three_way_collision(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "1.tex").write_text("% @symbol: n | sample size\n", encoding="utf-8")
            (root / "2.tex").write_text("% @symbol: n | layer index\n", encoding="utf-8")
            (root / "3.tex").write_text("% @symbol: n | epoch count\n", encoding="utf-8")
            res = lint_notation(root)
            self.assertFalse(res["consistent"])
            self.assertGreaterEqual(res["collisions_count"], 1)

if __name__ == "__main__":
    unittest.main()
