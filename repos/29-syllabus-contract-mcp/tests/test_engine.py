import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from syllabus_contract_mcp.engine import (  # noqa: E402
    audit_syllabus_contract,
    parse_syllabus_contract,
    verify_against_calendar,
)

SAMPLE = """Grading:
Midterm 30%
Final 70%

Policies:
Late work accepted within 48 hours.

Schedule:
Exam on 2026-05-10
"""


class TestSyllabusContract(unittest.TestCase):
    def test_parse_weights_and_dates(self) -> None:
        contract = parse_syllabus_contract(SAMPLE)
        self.assertEqual(contract["weight_total_percent"], 100)
        self.assertIn("2026-05-10", contract["dates_found"])

    def test_parse_empty_raises(self) -> None:
        with self.assertRaises(ValueError):
            parse_syllabus_contract("  ")

    def test_verify_calendar_mismatch(self) -> None:
        contract = parse_syllabus_contract(SAMPLE)
        res = verify_against_calendar(contract, ["2026-05-11"])
        self.assertFalse(res["aligned"])

    def test_audit_pass_with_calendar(self) -> None:
        res = audit_syllabus_contract(SAMPLE, calendar_dates=["2026-05-10"])
        self.assertTrue(res["audit_pass"])

    def test_audit_flags_bad_weights(self) -> None:
        bad = "Grading:\nQuiz 40%\nFinal 40%\n\nPolicies:\nHonor code.\n"
        res = audit_syllabus_contract(bad)
        self.assertFalse(res["audit_pass"])


if __name__ == "__main__":
    unittest.main()