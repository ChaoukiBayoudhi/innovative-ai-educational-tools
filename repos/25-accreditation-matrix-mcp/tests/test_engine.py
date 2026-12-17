import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from accreditation_matrix_mcp.engine import (  # noqa: E402
    audit_evidence_gaps,
    build_clo_outcome_matrix,
    list_frameworks,
)


class TestAccreditationMatrix(unittest.TestCase):
    def test_list_frameworks_counts(self) -> None:
        res = list_frameworks()
        ids = {f["id"]: f["outcome_count"] for f in res["frameworks"]}
        self.assertEqual(ids["ABET-EAC"], 7)
        self.assertEqual(ids["EUR-ACE"], 8)

    def test_build_matrix_coverage(self) -> None:
        clos = [
            {"id": "CLO1", "outcomes": ["SO1", "SO2"]},
            {"id": "CLO2", "outcomes": ["SO3"]},
        ]
        matrix = build_clo_outcome_matrix(clos, "ABET-EAC")
        self.assertEqual(matrix["framework"], "ABET-EAC")
        self.assertIn("SO4", matrix["outcomes_uncovered"])

    def test_unknown_framework_raises(self) -> None:
        with self.assertRaises(ValueError):
            build_clo_outcome_matrix([{"id": "C1", "outcomes": ["SO1"]}], "UNKNOWN")

    def test_empty_clos_raises(self) -> None:
        with self.assertRaises(ValueError):
            build_clo_outcome_matrix([], "CTI")

    def test_audit_evidence_gaps(self) -> None:
        matrix = build_clo_outcome_matrix(
            [{"id": "CLO1", "outcomes": ["CTI1", "CTI2"]}],
            "CTI",
        )
        gaps = audit_evidence_gaps(
            matrix,
            assessments=[{"id": "A1", "outcomes": ["CTI3"]}],
            artifacts=[],
        )
        self.assertIn("CTI4", gaps["evidence_gaps"])
        self.assertGreater(gaps["gap_count"], 0)


if __name__ == "__main__":
    unittest.main()