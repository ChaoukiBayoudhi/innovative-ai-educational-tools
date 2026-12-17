import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from concept_transfer_mcp.engine import generate_transfer_prompts, verify_transfer_answer  # noqa: E402


class TestConceptTransfer(unittest.TestCase):
    def test_generate_prompt_count(self) -> None:
        res = generate_transfer_prompts("conservation", "physics", "economics", count=3)
        self.assertEqual(res["prompt_count"], 3)

    def test_generate_invalid_count(self) -> None:
        with self.assertRaises(ValueError):
            generate_transfer_prompts("p", "a", "b", count=0)

    def test_verify_success(self) -> None:
        ans = (
            "In physics and economics, conservation maps similarly because "
            "resources transfer like energy flows."
        )
        res = verify_transfer_answer(ans, "physics", "economics", "conservation", min_chars=40)
        self.assertTrue(res["verified"])

    def test_verify_missing_domain(self) -> None:
        res = verify_transfer_answer(
            "conservation is important because transfer happens a lot in class.",
            "physics",
            "economics",
            "conservation",
        )
        self.assertFalse(res["verified"])
        self.assertIn("mentions_domain_b", res["missing"])

    def test_verify_min_chars(self) -> None:
        with self.assertRaises(ValueError):
            verify_transfer_answer("x", "a", "b", "p", min_chars=0)


if __name__ == "__main__":
    unittest.main()