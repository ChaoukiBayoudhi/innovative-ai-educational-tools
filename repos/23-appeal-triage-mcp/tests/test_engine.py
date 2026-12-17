import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from appeal_triage_mcp.engine import triage_grade_appeals, audit_extension_equity


class TestAppealTriage(unittest.TestCase):
    def test_arithmetic_first_and_equity(self):
        appeals = [
            {"id": "A1", "component_scores": [4, 5, 3], "recorded_total": 12, "age_days": 2},
            {"id": "A2", "component_scores": [4, 5, 5], "recorded_total": 12, "age_days": 7},
        ]
        res = triage_grade_appeals(appeals, sla_days=5)
        self.assertEqual(res["arithmetic_error_count"], 1)
        self.assertEqual(res["sla_overdue_count"], 1)
        self.assertEqual(res["triaged"][0]["appeal_id"], "A2")

        eq = audit_extension_equity([
            {"reason_category": "medical", "approved": True, "days_granted": 3},
            {"reason_category": "medical", "approved": False, "days_granted": 0},
        ])
        self.assertEqual(len(eq["inconsistency_flags"]), 1)



    def test_empty_appeals(self) -> None:
        res = triage_grade_appeals([])
        self.assertEqual(res["total_appeals"], 0)
        self.assertEqual(res["arithmetic_error_count"], 0)

    def test_missing_evidence_priority(self) -> None:
        appeals = [{
            "id": "A9", "component_scores": [5, 5], "recorded_total": 10,
            "age_days": 1, "evidence_attached": False,
        }]
        res = triage_grade_appeals(appeals)
        self.assertEqual(res["triaged"][0]["category"], "missing_evidence")
        self.assertEqual(res["triaged"][0]["priority"], 4)

    def test_ungraded_item_category(self) -> None:
        appeals = [{
            "id": "A8", "component_scores": [5, 5], "recorded_total": 10,
            "age_days": 1, "ungraded_item": True,
        }]
        res = triage_grade_appeals(appeals)
        self.assertEqual(res["triaged"][0]["category"], "ungraded_item")

    def test_extension_equity_consistent_category(self) -> None:
        eq = audit_extension_equity([
            {"reason_category": "travel", "approved": True, "days_granted": 2},
            {"reason_category": "travel", "approved": True, "days_granted": 2},
        ])
        self.assertEqual(eq["inconsistency_flags"], [])
        self.assertEqual(eq["by_category"]["travel"]["approval_rate"], 1.0)

    def test_sla_boundary_not_overdue(self) -> None:
        appeals = [{"id": "A1", "component_scores": [1], "recorded_total": 1, "age_days": 5}]
        res = triage_grade_appeals(appeals, sla_days=5)
        self.assertEqual(res["sla_overdue_count"], 0)

if __name__ == "__main__":
    unittest.main()
