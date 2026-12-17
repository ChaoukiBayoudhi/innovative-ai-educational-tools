import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from feedback_quality_mcp.engine import audit_feedback  # noqa: E402


class TestFeedbackQuality(unittest.TestCase):
    def test_strong_feedback_aligned(self) -> None:
        res = audit_feedback(
            [
                {
                    "id": "c1",
                    "text": (
                        "Clarify your thesis because the argument drifts in paragraph two. "
                        "Next, revise the evidence section to improve learning progress."
                    ),
                }
            ],
            rubric_criteria=["thesis"],
        )
        self.assertTrue(res["audited"][0]["nicol_aligned"])

    def test_generic_praise_flagged(self) -> None:
        res = audit_feedback([{"text": "Good job!"}])
        issues = res["audited"][0]["issues"]
        self.assertIn("generic_praise_without_action", issues)

    def test_rubric_tie_required(self) -> None:
        res = audit_feedback(
            [{"text": "Try to improve clarity in your draft next time."}],
            rubric_criteria=["organization"],
        )
        self.assertIn("rubric_criterion_not_referenced", res["audited"][0]["issues"])

    def test_empty_comments_raises(self) -> None:
        with self.assertRaises(ValueError):
            audit_feedback([])

    def test_mean_quality_score(self) -> None:
        res = audit_feedback(
            [
                {"text": "Revise the introduction for example to clarify the claim."},
                {"text": "Nice."},
            ]
        )
        self.assertEqual(res["comment_count"], 2)
        self.assertGreaterEqual(res["mean_quality_score"], 0)


if __name__ == "__main__":
    unittest.main()