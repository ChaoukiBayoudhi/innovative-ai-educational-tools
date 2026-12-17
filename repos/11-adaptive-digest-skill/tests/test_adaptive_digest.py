import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from adaptive_digest_skill.engine import build_asymmetric_digest

class TestAdaptiveDigest(unittest.TestCase):
    def test_asymmetric_compression_and_expansion(self) -> None:
        topics = [
            {"topic": "linear-algebra", "anchor": "Matrix multiplication composes linear maps."},
            {"topic": "backprop", "anchor": "Chain rule propagates loss gradients backward.", "exam_trap": "Watch transpose shapes."},
        ]
        logs = [
            {"topic": "linear-algebra", "correct": True},
            {"topic": "linear-algebra", "correct": True},
            {"topic": "backprop", "correct": False, "misconception": "M-TRANSPOSE"},
            {"topic": "backprop", "correct": False, "misconception": "M-CHAIN"},
        ]
        res = build_asymmetric_digest(topics, logs)
        self.assertEqual(res["counts"]["mastered"], 1)
        self.assertEqual(res["counts"]["weak_expanded"], 1)
        self.assertIn("M-TRANSPOSE", res["weak_expanded"][0]["observed_misconceptions"])
        self.assertIn("## Priority Deep-Dive", res["markdown_digest"])


    def test_empty_topics(self) -> None:
        res = build_asymmetric_digest([], [])
        self.assertEqual(res["counts"]["mastered"], 0)
        self.assertEqual(res["counts"]["weak_expanded"], 0)

    def test_custom_thresholds(self) -> None:
        topics = [{"topic": "t1", "anchor": "A"}, {"topic": "t2", "anchor": "B"}]
        logs = [
            {"topic": "t1", "correct": True},
            {"topic": "t2", "correct": False},
            {"topic": "t2", "correct": False},
        ]
        res = build_asymmetric_digest(topics, logs, mastery_threshold=0.99, weak_threshold=0.5)
        self.assertIn("counts", res)
        self.assertGreaterEqual(res["counts"]["weak_expanded"] + res["counts"]["mastered"], 1)

    def test_all_mastered_markdown(self) -> None:
        topics = [{"topic": "ok", "anchor": "fine"}]
        logs = [{"topic": "ok", "correct": True}, {"topic": "ok", "correct": True}]
        res = build_asymmetric_digest(topics, logs)
        self.assertEqual(res["counts"]["mastered"], 1)
        self.assertIn("markdown_digest", res)

    def test_unknown_topic_in_logs_ignored_safely(self) -> None:
        topics = [{"topic": "known", "anchor": "x"}]
        logs = [{"topic": "ghost", "correct": False}]
        res = build_asymmetric_digest(topics, logs)
        self.assertIsInstance(res["counts"], dict)

if __name__ == "__main__":
    unittest.main()
