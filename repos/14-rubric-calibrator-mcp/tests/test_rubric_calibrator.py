import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from rubric_calibrator_mcp.engine import audit_rubric_ambiguity, compute_inter_rater_reliability

class TestRubricCalibrator(unittest.TestCase):
    def test_kappa_and_ambiguity(self) -> None:
        perfect = compute_inter_rater_reliability([1, 2, 3, 4], [1, 2, 3, 4])
        self.assertEqual(perfect["quadratic_weighted_kappa"], 1.0)
        self.assertEqual(perfect["reliability_band"], "excellent")

        noisy = compute_inter_rater_reliability([4, 4, 3, 2, 1], [1, 2, 3, 4, 4])
        self.assertEqual(noisy["reliability_band"], "poor_needs_recalibration")

        amb = audit_rubric_ambiguity([{"name": "Clarity", "levels": {"high": "Good and adequate", "low": "Weak"}}])
        self.assertEqual(amb["criteria_needing_revision"], 1)
        self.assertTrue(len(amb["findings"][0]["vague_anchors"]) >= 2)


    def test_empty_raters_raise(self) -> None:
        with self.assertRaises(ValueError):
            compute_inter_rater_reliability([], [])

    def test_mismatched_lengths_raise(self) -> None:
        with self.assertRaises(ValueError):
            compute_inter_rater_reliability([1, 2], [1])

    def test_french_vague_terms(self) -> None:
        amb = audit_rubric_ambiguity([
            {"name": "Clarté", "levels": {"haut": "assez bien et approprié", "bas": "3 erreurs max"}}
        ])
        self.assertGreaterEqual(amb["criteria_needing_revision"], 1)

    def test_within_one_and_bias(self) -> None:
        r = compute_inter_rater_reliability([3, 3, 3, 3], [2, 2, 2, 2], min_score=1, max_score=5)
        self.assertEqual(r["within_one_agreement"], 1.0)
        self.assertEqual(r["mean_bias_a_minus_b"], 1.0)

    def test_empty_criteria(self) -> None:
        amb = audit_rubric_ambiguity([])
        self.assertEqual(amb["criteria_needing_revision"], 0)

if __name__ == "__main__":
    unittest.main()
