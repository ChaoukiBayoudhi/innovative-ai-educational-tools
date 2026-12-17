import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from deep_probe_mcp.cli import main as cli_main
from deep_probe_mcp.engine import compute_mastery_vector, generate_perturbations

class TestDeepProbe(unittest.TestCase):
    def test_perturb_and_mastery(self) -> None:
        p = generate_perturbations("RAG", constraint="strict latency", assumption="fresh index")
        self.assertEqual(p["probe_count"], 5)
        self.assertIn("strict latency", p["probes"][0]["prompt"])
        m = compute_mastery_vector([
            {"concept": "RAG", "kind": "recall", "score": 0.9},
            {"concept": "RAG", "kind": "transfer", "score": 0.3},
            {"concept": "SQL", "kind": "recall", "score": 0.85},
            {"concept": "SQL", "kind": "transfer", "score": 0.8},
        ])
        by_c = {v["concept"]: v for v in m["vectors"]}
        self.assertEqual(by_c["RAG"]["quadrant"], "fragile_recall")
        self.assertEqual(by_c["SQL"]["quadrant"], "deep_mastery")
        self.assertEqual(cli_main(["perturb", "Transformers"]), 0)


    def test_empty_mastery_records(self) -> None:
        m = compute_mastery_vector([])
        self.assertEqual(m["concept_count"], 0)
        self.assertEqual(m["vectors"], [])

    def test_score_clamping_and_novice_gap(self) -> None:
        m = compute_mastery_vector([
            {"concept": "X", "kind": "recall", "score": 2.0},
            {"concept": "X", "kind": "transfer", "score": -1.0},
            {"concept": "Y", "kind": "recall", "score": 0.2},
            {"concept": "Y", "kind": "transfer", "score": 0.1},
        ])
        by = {v["concept"]: v for v in m["vectors"]}
        self.assertEqual(by["X"]["surface_recall"], 1.0)
        self.assertEqual(by["X"]["transfer_depth"], 0.0)
        self.assertEqual(by["Y"]["quadrant"], "novice_gap")

    def test_max_probes_boundary(self) -> None:
        p = generate_perturbations("Cache", max_probes=2)
        self.assertEqual(p["probe_count"], 2)
        p0 = generate_perturbations("Cache", max_probes=0)
        self.assertEqual(p0["probe_count"], 0)

    def test_developing_transfer_quadrant(self) -> None:
        m = compute_mastery_vector([
            {"concept": "Z", "kind": "recall", "score": 0.4},
            {"concept": "Z", "kind": "transfer", "score": 0.6},
        ])
        self.assertEqual(m["vectors"][0]["quadrant"], "developing_transfer")

if __name__ == "__main__":
    unittest.main()
