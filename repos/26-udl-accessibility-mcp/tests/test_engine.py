import tempfile
import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from udl_accessibility_mcp.engine import audit_accessibility  # noqa: E402


class TestUdlAccessibility(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_missing_alt_and_heading_skip(self) -> None:
        (self.root / "lesson.md").write_text(
            "# Title\n![](fig.png)\n### Skipped h3\n",
            encoding="utf-8",
        )
        res = audit_accessibility(str(self.root))
        rules = {f["rule"] for f in res["findings"]}
        self.assertIn("missing_alt_text", rules)
        self.assertIn("heading_skip", rules)
        self.assertFalse(res["udl_pass"])

    def test_clean_markdown_passes(self) -> None:
        (self.root / "ok.md").write_text(
            "# Title\n\n![diagram](x.png)\n\n## Section\n",
            encoding="utf-8",
        )
        res = audit_accessibility(str(self.root))
        self.assertEqual(res["high_severity"], 0)

    def test_tex_includegraphics_without_caption(self) -> None:
        (self.root / "fig.tex").write_text(
            "\\includegraphics{a.pdf}\n",
            encoding="utf-8",
        )
        res = audit_accessibility(str(self.root))
        rules = {f["rule"] for f in res["findings"]}
        self.assertIn("tex_figure_without_caption", rules)

    def test_missing_course_dir_raises(self) -> None:
        with self.assertRaises(ValueError):
            audit_accessibility("/nonexistent/course/path")

    def test_empty_dir_no_pass(self) -> None:
        res = audit_accessibility(str(self.root))
        self.assertEqual(res["files_scanned"], 0)
        self.assertFalse(res["udl_pass"])


if __name__ == "__main__":
    unittest.main()