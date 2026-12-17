import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from peer_review_calib_mcp.engine import calibrate_peer_reviews, detect_collusion_rings  # noqa: E402


class TestPeerReviewCalib(unittest.TestCase):
    def test_calibrate_flags_outlier(self) -> None:
        reviews = [
            {"reviewer_id": "R1", "reviewee_id": "A", "score": 3},
            {"reviewer_id": "R1", "reviewee_id": "B", "score": 3},
            {"reviewer_id": "R1", "reviewee_id": "C", "score": 10},
        ]
        res = calibrate_peer_reviews(reviews, z_threshold=1.0)
        self.assertEqual(res["outlier_count"], 1)

    def test_calibrate_empty_raises(self) -> None:
        with self.assertRaises(ValueError):
            calibrate_peer_reviews([])

    def test_collusion_ring_detected(self) -> None:
        reviews = [
            {"reviewer_id": "A", "reviewee_id": "B", "score": 9},
            {"reviewer_id": "B", "reviewee_id": "A", "score": 9},
            {"reviewer_id": "A", "reviewee_id": "B", "score": 8},
            {"reviewer_id": "B", "reviewee_id": "A", "score": 8},
        ]
        res = detect_collusion_rings(reviews, min_reciprocal=2, generous_threshold=7)
        self.assertEqual(res["ring_count"], 1)

    def test_collusion_empty_reviews(self) -> None:
        res = detect_collusion_rings([])
        self.assertEqual(res["rings"], [])

    def test_invalid_min_reciprocal(self) -> None:
        with self.assertRaises(ValueError):
            detect_collusion_rings([{"reviewer_id": "a", "reviewee_id": "b", "score": 1}], min_reciprocal=0)


if __name__ == "__main__":
    unittest.main()