import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from cbm_calibration_mcp.engine import score_cbm_responses

class TestCbmCalibration(unittest.TestCase):
    def test_cbm_and_calibration(self) -> None:
        res = score_cbm_responses([
            {"item_id": "Q1", "correct": True, "certainty_level": 3},
            {"item_id": "Q2", "correct": False, "certainty_level": 3},
            {"item_id": "Q3", "correct": True, "certainty_level": 1},
        ])
        self.assertEqual(res["cbm_score"], -2)  # +3 - 6 + 1
        self.assertEqual(res["dangerous_misconceptions"], 1)
        self.assertEqual(res["tentative_or_lucky_correct"], 1)


    def test_empty_responses(self) -> None:
        with self.assertRaises(ValueError):
            score_cbm_responses([])

    def test_all_correct_high_certainty(self) -> None:
        res = score_cbm_responses([
            {"item_id": "a", "correct": True, "certainty_level": 3},
            {"item_id": "b", "correct": True, "certainty_level": 3},
        ])
        self.assertEqual(res["dangerous_misconceptions"], 0)
        self.assertEqual(res["cbm_score"], 6)

    def test_certainty_bounds(self) -> None:
        res = score_cbm_responses([
            {"item_id": "a", "correct": False, "certainty_level": 1},
            {"item_id": "b", "correct": False, "certainty_level": 2},
        ])
        self.assertIn("mean_brier_score", res)
        self.assertIsInstance(res["cbm_score"], (int, float))

    def test_malformed_missing_fields_defaults(self) -> None:
        # engine should tolerate sparse dicts or raise cleanly
        try:
            res = score_cbm_responses([{"item_id": "x"}])
            self.assertIn("cbm_score", res)
        except (KeyError, ValueError, TypeError):
            pass

if __name__ == "__main__":
    unittest.main()
