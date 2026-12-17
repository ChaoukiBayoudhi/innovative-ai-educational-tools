import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from plagiarism_style_mcp.engine import compare_draft_snapshots, pairwise_overlap  # noqa: E402


class TestPlagiarismStyle(unittest.TestCase):
    def test_compare_detects_shift(self) -> None:
        snaps = [
            {"id": "d1", "text": "Short words. Simple tone."},
            {
                "id": "d2",
                "text": (
                    "Furthermore, the extraordinarily sophisticated methodological framework "
                    "demonstrates comprehensive articulation; consequently, elaboration ensues."
                ),
            },
        ]
        res = compare_draft_snapshots(snaps, shift_threshold=0.1)
        self.assertTrue(res["pairwise_shifts"][0]["style_shift_suspect"])
        self.assertIn("disclaimer", res)

    def test_compare_requires_two_snapshots(self) -> None:
        with self.assertRaises(ValueError):
            compare_draft_snapshots([{"text": "only one"}])

    def test_pairwise_identical_high_overlap(self) -> None:
        t = "The quick brown fox jumps."
        res = pairwise_overlap(t, t, n=5)
        self.assertEqual(res["jaccard"], 1.0)

    def test_pairwise_disjoint_low(self) -> None:
        res = pairwise_overlap("aaaaa", "bbbbb", n=5)
        self.assertEqual(res["jaccard"], 0.0)

    def test_invalid_n_raises(self) -> None:
        with self.assertRaises(ValueError):
            pairwise_overlap("a", "b", n=1)


if __name__ == "__main__":
    unittest.main()