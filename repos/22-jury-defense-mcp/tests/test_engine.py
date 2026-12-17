import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from jury_defense_mcp.engine import audit_defense_readiness, schedule_jury_defenses


class TestJuryDefense(unittest.TestCase):
    def test_readiness_and_jury(self):
        subs = [
            {"student_id": "S1", "milestones": {"manuscript": True, "plagiarism_check": True, "slides": True, "advisor_signoff": True}},
            {"student_id": "S2", "milestones": {"manuscript": True, "plagiarism_check": False}},
        ]
        ready = audit_defense_readiness(subs)
        self.assertEqual(ready["ready"], ["S1"])
        self.assertEqual(ready["blocked_count"], 1)

        sched = schedule_jury_defenses(
            [{"id": "D1", "supervisor": "ProfA"}, {"id": "D2", "supervisor": "ProfB"}],
            faculty=["ProfA", "ProfB", "ProfC", "ProfD"],
            rooms=["Room1"],
            slots=["09:00", "10:00"],
        )
        self.assertEqual(len(sched["unscheduled"]), 0)
        for a in sched["assignments"]:
            self.assertNotEqual(a["supervisor"], a["chair"])
            self.assertNotEqual(a["supervisor"], a["reviewer"])



    def test_empty_submissions(self) -> None:
        ready = audit_defense_readiness([])
        self.assertEqual(ready["ready"], [])
        self.assertEqual(ready["blocked_count"], 0)

    def test_custom_required_milestones(self) -> None:
        subs = [{"student_id": "S1", "milestones": {"report": True}}]
        ready = audit_defense_readiness(subs, required_milestones=["report", "code"])
        self.assertEqual(ready["ready"], [])
        self.assertEqual(ready["blocked_count"], 1)

    def test_insufficient_faculty_unschedules(self) -> None:
        sched = schedule_jury_defenses(
            [{"id": "D1", "supervisor": "ProfA"}],
            faculty=["ProfA"],
            rooms=["R1"],
            slots=["09:00"],
        )
        self.assertEqual(len(sched["unscheduled"]), 1)

    def test_room_slot_conflict(self) -> None:
        sched = schedule_jury_defenses(
            [{"id": "D1", "supervisor": "A"}, {"id": "D2", "supervisor": "B"}],
            faculty=["A", "B", "C", "D", "E", "F"],
            rooms=["R1"],
            slots=["09:00"],
        )
        self.assertEqual(len(sched["assignments"]) + len(sched["unscheduled"]), 2)
        self.assertLessEqual(len(sched["assignments"]), 1)

if __name__ == "__main__":
    unittest.main()
