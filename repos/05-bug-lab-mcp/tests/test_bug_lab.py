"""Unit tests for bug-lab-mcp."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

SRC_DIR = Path(__file__).resolve().parents[1] / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from bug_lab_mcp.cli import main as cli_main  # noqa: E402
from bug_lab_mcp.engine import (  # noqa: E402
    build_student_lab,
    list_fault_catalog,
    load_fault_specs,
    verify_fault_injection,
)

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"
CLEAN_APP = EXAMPLES / "clean_app"
FAULTS_JSON = EXAMPLES / "faults.json"


class TestBugLab(unittest.TestCase):
    def test_catalog_nonempty(self) -> None:
        cat = list_fault_catalog()
        cats = {c["category"] for c in cat}
        self.assertIn("off_by_one", cats)
        self.assertIn("sql_injection", cats)
        self.assertIn("race_condition", cats)

    def test_surgical_fault_isolation_and_restore(self) -> None:
        specs = load_fault_specs(FAULTS_JSON)
        report = verify_fault_injection(CLEAN_APP, "test_app.py", specs)
        self.assertTrue(report.baseline_passed)
        self.assertEqual(report.total_faults, 2)
        self.assertEqual(report.isolated_faults, 2)
        self.assertTrue(report.to_dict()["all_isolated"])
        for res in report.results:
            self.assertTrue(res.isolated)
            self.assertTrue(res.restore_passed)
            self.assertIn("--- clean/app.py", res.unified_diff)

    def test_build_student_lab_artifacts(self) -> None:
        specs = load_fault_specs(FAULTS_JSON)
        with tempfile.TemporaryDirectory() as tmp:
            built = build_student_lab(CLEAN_APP, specs, tmp)
            self.assertEqual(built["faults_applied"], 2)
            student_app = Path(built["student_dir"]) / "app.py"
            code = student_app.read_text(encoding="utf-8")
            self.assertIn("percent >= 100", code)
            self.assertTrue(Path(built["lab_sheet"]).exists())
            key = json.loads(Path(built["instructor_key"]).read_text(encoding="utf-8"))
            self.assertEqual(len(key), 2)

    def test_cli_verify_exit_zero(self) -> None:
        rc = cli_main(["verify", str(CLEAN_APP), "test_app.py", str(FAULTS_JSON)])
        self.assertEqual(rc, 0)


if __name__ == "__main__":
    unittest.main()
