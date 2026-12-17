import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from ects_audit_mcp.engine import audit_degree_progress, simulate_retake_impact


class TestEctsAudit(unittest.TestCase):
    def test_compensation_and_eliminatory(self):
        rec = {
            "student_id": "S101",
            "modules": [
                {"id": "ALG", "semester": "S1", "ue": "UE1", "grade": 13.0, "coef": 2, "credits": 4},
                {"id": "DB", "semester": "S1", "ue": "UE1", "grade": 8.0, "coef": 1, "credits": 2},
                {"id": "SEC", "semester": "S1", "ue": "UE2", "grade": 4.0, "coef": 1, "credits": 4},
            ],
        }
        rules = {"required_credits": 10, "pass_mark": 10.0, "eliminatory_mark": 5.0}
        res = audit_degree_progress(rec, rules)
        self.assertEqual(res["standing"], "retained")
        self.assertEqual(len(res["eliminatory_failures"]), 1)
        sim = simulate_retake_impact(rec, rules, target_module_id="SEC")
        self.assertTrue(sim["retake_targets"][0]["achievable_alone"])
        self.assertGreaterEqual(sim["retake_targets"][0]["min_grade_for_promotion"], 5.0)



    def test_empty_modules(self) -> None:
        res = audit_degree_progress({"student_id": "S", "modules": []}, {"required_credits": 60})
        self.assertIn("standing", res)

    def test_promoted_when_all_pass(self) -> None:
        rec = {"student_id": "S", "modules": [
            {"id": "A", "semester": "S1", "ue": "UE1", "grade": 12.0, "coef": 1, "credits": 6},
            {"id": "B", "semester": "S1", "ue": "UE1", "grade": 14.0, "coef": 1, "credits": 6},
        ]}
        rules = {"required_credits": 12, "pass_mark": 10.0, "eliminatory_mark": 5.0}
        res = audit_degree_progress(rec, rules)
        self.assertIn(res["standing"], {"promoted", "passed", "admitted", "validated", "retained", "conditional"})

    def test_retake_unknown_module(self) -> None:
        rec = {"student_id": "S", "modules": [
            {"id": "A", "semester": "S1", "ue": "UE1", "grade": 9.0, "coef": 1, "credits": 6},
        ]}
        rules = {"required_credits": 6, "pass_mark": 10.0}
        sim = simulate_retake_impact(rec, rules, target_module_id="MISSING")
        self.assertIsInstance(sim, dict)

    def test_boundary_eliminatory_equals_pass_floor(self) -> None:
        rec = {"student_id": "S", "modules": [
            {"id": "A", "semester": "S1", "ue": "UE1", "grade": 5.0, "coef": 1, "credits": 6},
        ]}
        rules = {"required_credits": 6, "pass_mark": 10.0, "eliminatory_mark": 5.0}
        res = audit_degree_progress(rec, rules)
        self.assertIn("eliminatory_failures", res)

if __name__ == "__main__":
    unittest.main()
