"""Unit tests for course-sync-mcp."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

SRC_DIR = Path(__file__).resolve().parents[1] / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from course_sync_mcp.cli import main as cli_main  # noqa: E402
from course_sync_mcp.engine import (  # noqa: E402
    check_sync_status,
    generate_sync_diff,
    save_lockfile,
    verify_against_lockfile,
)

SAMPLE_DIR = Path(__file__).resolve().parents[1] / "examples" / "synced_course"


class TestCourseSync(unittest.TestCase):
    def test_detects_stale_anchor_version_drift_and_glossary_gaps(self) -> None:
        report = check_sync_status(SAMPLE_DIR)
        self.assertFalse(report.in_sync)
        self.assertEqual(report.files_scanned, 4)
        self.assertEqual(report.anchors_total, 2)

        # Stale slide copy of eq-attention
        stale_ids = {s.anchor_id for s in report.stale_anchors}
        self.assertIn("eq-attention", stale_ids)
        eq_issue = next(s for s in report.stale_anchors if s.anchor_id == "eq-attention")
        self.assertIn("formula_mismatch", eq_issue.reasons)
        self.assertIn("version_mismatch", eq_issue.reasons)
        self.assertIn("Django 5.1", eq_issue.unified_diff)
        self.assertIn("Django 6.1.3", eq_issue.unified_diff)

        # Missing summary role for term:backpropagation
        missing_map = {m.anchor_id: m.missing_roles for m in report.missing_anchor_roles}
        self.assertIn("summary", missing_map.get("term:backpropagation", []))

        # Global version drift for Django
        drift_techs = {v.technology for v in report.version_drift}
        self.assertIn("django", drift_techs)

        # Bilingual glossary gaps (TBD + missing term:backpropagation)
        gap_issues = {g["issue"] for g in report.glossary_gaps}
        self.assertIn("missing_fr_translation", gap_issues)
        self.assertIn("missing_from_glossary", gap_issues)

    def test_targeted_diff_filter(self) -> None:
        diffs = generate_sync_diff(SAMPLE_DIR, anchor_id="eq-attention")
        self.assertEqual(len(diffs), 1)
        self.assertEqual(diffs[0]["target_role"], "slides")

    def test_lockfile_roundtrip_and_change_detection(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            notes = root / "notes.md"
            notes.write_text(
                "<!-- @anchor: def-rag role=notes source -->\nRAG uses Python 3.13.\n<!-- @end-anchor: def-rag -->\n",
                encoding="utf-8",
            )
            lock = save_lockfile(root)
            clean_res = verify_against_lockfile(root, lock)
            self.assertTrue(clean_res["clean"])

            notes.write_text(
                "<!-- @anchor: def-rag role=notes source -->\nRAG uses Python 3.14.\n<!-- @end-anchor: def-rag -->\n",
                encoding="utf-8",
            )
            dirty_res = verify_against_lockfile(root, lock)
            self.assertFalse(dirty_res["clean"])
            self.assertEqual(dirty_res["changed_anchors"][0]["anchor_id"], "def-rag")

    def test_cli_check_exit_zero(self) -> None:
        rc = cli_main(["check", str(SAMPLE_DIR)])
        self.assertEqual(rc, 0)


if __name__ == "__main__":
    unittest.main()
