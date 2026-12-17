import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from workload_balance_mcp.engine import audit_student_deadlines, balance_faculty_service_load


class TestWorkloadBalance(unittest.TestCase):
    def test_deadlines_and_faculty_load(self):
        assessments = [
            {"title": "AI Exam", "week": 7, "weight": 2.0},
            {"title": "DB Project", "week": 7, "weight": 2.0},
            {"title": "Sec Quiz", "week": 4, "weight": 1.0},
        ]
        res = audit_student_deadlines(assessments, week_cap_weight=3.0)
        self.assertEqual(res["congested_weeks"], [7])
        self.assertEqual(len(res["suggestions"]), 1)

        fac = balance_faculty_service_load([
            {"name": "ProfA", "cm_hours": 60, "td_hours": 80, "tp_hours": 40, "pfe_count": 3, "jury_count": 2, "quota_td_eq": 192},
            {"name": "ProfB", "cm_hours": 40, "td_hours": 60, "tp_hours": 40, "pfe_count": 1, "jury_count": 1, "quota_td_eq": 150},
        ])
        self.assertEqual(fac["faculty"][0]["status"], "overloaded")
        self.assertGreater(fac["load_spread_td_eq"], 0)



    def test_empty_assessments(self) -> None:
        res = audit_student_deadlines([])
        self.assertEqual(res["congested_weeks"], [])
        self.assertEqual(res["suggestions"], [])

    def test_exactly_at_cap_not_congested(self) -> None:
        res = audit_student_deadlines([
            {"title": "A", "week": 3, "weight": 3.0},
        ], week_cap_weight=3.0)
        self.assertEqual(res["congested_weeks"], [])

    def test_balanced_faculty(self) -> None:
        fac = balance_faculty_service_load([
            {"name": "P", "cm_hours": 0, "td_hours": 192, "tp_hours": 0, "pfe_count": 0, "jury_count": 0, "quota_td_eq": 192},
        ])
        self.assertEqual(fac["faculty"][0]["status"], "balanced")
        self.assertEqual(fac["load_spread_td_eq"], 0.0)

    def test_underloaded_status(self) -> None:
        fac = balance_faculty_service_load([
            {"name": "P", "cm_hours": 0, "td_hours": 10, "tp_hours": 0, "pfe_count": 0, "jury_count": 0, "quota_td_eq": 192},
        ])
        self.assertEqual(fac["faculty"][0]["status"], "underloaded")

    def test_custom_coeffs(self) -> None:
        fac = balance_faculty_service_load(
            [{"name": "P", "cm_hours": 10, "td_hours": 0, "tp_hours": 0, "pfe_count": 0, "jury_count": 0, "quota_td_eq": 10}],
            coeffs={"cm": 1.0, "td": 1.0, "tp": 1.0, "pfe_supervision": 1.0, "jury": 1.0},
        )
        self.assertEqual(fac["faculty"][0]["status"], "balanced")

if __name__ == "__main__":
    unittest.main()
