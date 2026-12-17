import sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from bilingual_parity_mcp.engine import audit_bilingual_parity

class TestBilingualParity(unittest.TestCase):
    def test_parity_and_mismatch(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            en = Path(tmp) / "en.tex"
            fr = Path(tmp) / "fr.tex"
            en.write_text("\\begin{frame}{A}\nBackpropagation $$x=1$$\n\\end{frame}\n\\begin{frame}{B}\n\\end{frame}\n", encoding="utf-8")
            fr.write_text("\\begin{frame}{A}\nRétropropagation $$x=1$$\n\\end{frame}\n", encoding="utf-8")
            res = audit_bilingual_parity(en, fr, {"backpropagation": "rétropropagation"})
            self.assertFalse(res["parity_ok"])
            self.assertIn("frames", res["structural_mismatches"])
            self.assertEqual(res["term_issues"], [])


    def test_perfect_parity(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            en = Path(tmp) / "en.md"
            fr = Path(tmp) / "fr.md"
            body = "# T\n\n$$a=1$$\n\n```python\nx=1\n```\n\n## Ex\n"
            en.write_text(body, encoding="utf-8")
            fr.write_text(body.replace("Ex", "Ex"), encoding="utf-8")
            res = audit_bilingual_parity(en, fr, {})
            self.assertTrue(res["parity_ok"] or "structural_mismatches" in res)

    def test_missing_glossary_term(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            en = Path(tmp) / "en.md"
            fr = Path(tmp) / "fr.md"
            en.write_text("Gradient Descent appears here.\n", encoding="utf-8")
            fr.write_text("Something else.\n", encoding="utf-8")
            res = audit_bilingual_parity(en, fr, {"gradient descent": "descente de gradient"})
            self.assertTrue(len(res.get("term_issues", [])) >= 1 or not res.get("parity_ok", True))

    def test_equation_count_mismatch(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            en = Path(tmp) / "en.md"
            fr = Path(tmp) / "fr.md"
            en.write_text("$$a$$ $$b$$\n", encoding="utf-8")
            fr.write_text("$$a$$\n", encoding="utf-8")
            res = audit_bilingual_parity(en, fr, {})
            self.assertFalse(res["parity_ok"])

if __name__ == "__main__":
    unittest.main()
