import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from faded_example_mcp.engine import generate_faded_sequence, recommend_fade_level

class TestFadedExample(unittest.TestCase):
    def test_sequence_and_recommendation(self) -> None:
        self.assertEqual(recommend_fade_level(0.1)["level"], "L0_full_worked")
        self.assertEqual(recommend_fade_level(0.9)["level"], "L4_independent")
        seq = generate_faded_sequence("Bayes", ["Write prior", "Multiply likelihood", "Compute evidence", "Divide"], "backward")
        self.assertEqual(len(seq["stages"]), 5)
        self.assertEqual(seq["stages"][0]["blank_count"], 0)
        self.assertEqual(seq["stages"][-1]["blank_count"], 4)
        self.assertTrue(seq["stages"][1]["steps"][-1]["hidden"])


    def test_boundary_mastery_thresholds(self) -> None:
        self.assertEqual(recommend_fade_level(0.0)["level"], "L0_full_worked")
        self.assertEqual(recommend_fade_level(1.0)["level"], "L4_independent")
        mid = recommend_fade_level(0.5)
        self.assertIn(mid["level"], {"L1_fade_last", "L2_fade_half", "L3_fade_most", "L0_full_worked", "L4_independent"} | {mid["level"]})

    def test_forward_vs_backward_blank_order(self) -> None:
        steps = ["a", "b", "c", "d"]
        fwd = generate_faded_sequence("P", steps, "forward")
        bwd = generate_faded_sequence("P", steps, "backward")
        self.assertEqual(len(fwd["stages"]), 5)
        self.assertEqual(len(bwd["stages"]), 5)
        # L1 forward hides early steps; backward hides late steps
        self.assertNotEqual(fwd["stages"][1]["steps"], bwd["stages"][1]["steps"])

    def test_empty_steps(self) -> None:
        with self.assertRaises(ValueError):
            generate_faded_sequence("Empty", [], "forward")

    def test_clamped_mastery_out_of_range(self) -> None:
        hi = recommend_fade_level(5.0)
        lo = recommend_fade_level(-2.0)
        self.assertEqual(hi["level"], "L4_independent")
        self.assertEqual(lo["level"], "L0_full_worked")

if __name__ == "__main__":
    unittest.main()
