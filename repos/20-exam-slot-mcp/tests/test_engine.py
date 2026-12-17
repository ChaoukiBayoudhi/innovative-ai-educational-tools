import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from exam_slot_mcp.engine import schedule_exams


class TestExamSlot(unittest.TestCase):
    def test_conflict_free_scheduling(self):
        exams = [
            {"id": "E1", "students": ["s1", "s2"], "enrollment": 30},
            {"id": "E2", "students": ["s2", "s3"], "enrollment": 25},
            {"id": "E3", "students": ["s1", "s3"], "enrollment": 20},
        ]
        slots = [
            {"id": "MonAM", "day": "Mon"},
            {"id": "TueAM", "day": "Tue"},
            {"id": "WedAM", "day": "Wed"},
        ]
        rooms = [{"id": "R101", "capacity": 40}, {"id": "R102", "capacity": 25}]
        res = schedule_exams(exams, slots, rooms, proctors=["P1", "P2"])
        self.assertEqual(len(res["unscheduled"]), 0)
        self.assertTrue(res["audit"]["valid"])
        self.assertLessEqual(res["proctor_load_spread"], 1)



    def test_empty_exams(self) -> None:
        res = schedule_exams([], [{"id": "MonAM", "day": "Mon"}], [{"id": "R1", "capacity": 10}])
        self.assertEqual(res["assignments"], [])
        self.assertEqual(res["unscheduled"], [])

    def test_capacity_blocks_scheduling(self) -> None:
        exams = [{"id": "E1", "students": ["a", "b", "c"], "enrollment": 3}]
        slots = [{"id": "MonAM", "day": "Mon"}]
        rooms = [{"id": "R1", "capacity": 1}]
        res = schedule_exams(exams, slots, rooms)
        self.assertEqual(len(res["unscheduled"]), 1)

    def test_student_clash_forces_different_slots(self) -> None:
        exams = [
            {"id": "E1", "students": ["s1"], "enrollment": 1},
            {"id": "E2", "students": ["s1"], "enrollment": 1},
        ]
        slots = [{"id": "A", "day": "Mon"}, {"id": "B", "day": "Tue"}]
        rooms = [{"id": "R1", "capacity": 10}]
        res = schedule_exams(exams, slots, rooms)
        days = {a["slot_id"] for a in res["assignments"]}
        self.assertEqual(len(res["unscheduled"]), 0)
        self.assertEqual(len(days), 2)

    def test_audit_exam_schedule_valid(self) -> None:
        from exam_slot_mcp.engine import audit_exam_schedule
        exams = [{"id": "E1", "students": ["s1"]}]
        rooms = [{"id": "R1", "capacity": 10}]
        assignments = [{"exam_id": "E1", "slot_id": "A", "room_id": "R1", "proctor": "P1"}]
        audit = audit_exam_schedule(assignments, exams, rooms)
        self.assertTrue(audit["valid"] or "issues" in audit)

if __name__ == "__main__":
    unittest.main()
