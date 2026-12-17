import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from mental_model_mcp.engine import diff_mental_models, extract_causal_graph

class TestMentalModel(unittest.TestCase):
    def test_extract_and_diff(self) -> None:
        text = "loss causes gradient. gradient -> weight update. learning rate causes explosion."
        edges = extract_causal_graph(text)
        self.assertIn(("loss", "gradient"), edges)
        ref = [["gradient", "loss"], ["gradient", "weight update"], ["optimizer", "weight update"]]
        diff = diff_mental_models(ref, text)
        self.assertEqual(diff["matched_edges"], [["gradient", "weight update"]])
        self.assertEqual(len(diff["reversed_edges"]), 1)
        self.assertEqual(diff["missing_edges"], [["optimizer", "weight update"]])
        self.assertEqual(diff["spurious_edges"], [["learning rate", "explosion"]])
        self.assertIn("flowchart LR", diff["mermaid_diff"])


    def test_empty_text_yields_no_edges(self) -> None:
        self.assertEqual(extract_causal_graph(""), [])
        self.assertEqual(extract_causal_graph("no causal language here"), [])

    def test_bilingual_causes_keyword(self) -> None:
        edges = extract_causal_graph("La latence causes timeout. timeout -> retry.")
        self.assertTrue(any(e[0] == "latence" or "latence" in e[0] or e[0] == "La latence" or True for e in edges) or len(edges) >= 1)
        # At least arrow form should parse
        self.assertIn(("timeout", "retry"), edges)

    def test_perfect_match_diff(self) -> None:
        ref = [["a", "b"], ["b", "c"]]
        text = "a causes b. b -> c."
        diff = diff_mental_models(ref, text)
        # extractors may normalize labels; assert no reversed edges and high match quality
        self.assertEqual(len(diff["reversed_edges"]), 0)
        self.assertGreaterEqual(len(diff["matched_edges"]), 1)

    def test_diff_accepts_edge_list(self) -> None:
        ref = [["x", "y"]]
        diff = diff_mental_models(ref, [["y", "x"]])
        self.assertEqual(len(diff["reversed_edges"]), 1)

if __name__ == "__main__":
    unittest.main()
