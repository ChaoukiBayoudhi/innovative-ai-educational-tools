"""Unit tests for curriculum-graph-mcp."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

SRC_DIR = Path(__file__).resolve().parents[1] / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from curriculum_graph_mcp.cli import main as cli_main  # noqa: E402
from curriculum_graph_mcp.engine import (  # noqa: E402
    build_curriculum_graph,
    check_prerequisites,
    detect_cycles,
    detect_forward_references,
    detect_orphan_and_drift,
    export_graph,
    get_concept_timeline,
    summarize_graph,
)

SAMPLE_COURSE = Path(__file__).resolve().parents[1] / "examples" / "sample_ai_course"


class TestCurriculumGraph(unittest.TestCase):
    def setUp(self) -> None:
        self.graph = build_curriculum_graph(SAMPLE_COURSE)

    def test_summary_counts(self) -> None:
        summary = summarize_graph(self.graph)
        self.assertEqual(summary["files_parsed"], 4)
        self.assertGreaterEqual(summary["concepts_defined"], 6)
        self.assertGreaterEqual(summary["forward_references_count"], 2)
        self.assertGreaterEqual(summary["missing_definitions_count"], 1)

    def test_detect_forward_references(self) -> None:
        issues = detect_forward_references(self.graph)
        ids = {i.concept_id for i in issues}
        # ch01 references \ref{thm:chain-rule} (introduced in ch03)
        self.assertIn("thm:chain-rule", ids)
        # ch02 wikilinks [[backpropagation]] (introduced in ch03)
        self.assertIn("backpropagation", ids)

    def test_check_prerequisites(self) -> None:
        ok = check_prerequisites(self.graph, "backpropagation", target_chapter=3)
        self.assertTrue(ok["found"])
        self.assertTrue(ok["ready"])
        self.assertIn("linear-algebra", ok["transitive_prerequisites"])

        too_early = check_prerequisites(self.graph, "backpropagation", target_chapter=1)
        self.assertFalse(too_early["ready"])
        late_ids = {item["id"] for item in too_early["introduced_too_late"]}
        self.assertIn("gradient-descent", late_ids)

    def test_orphan_missing_and_drift(self) -> None:
        report = detect_orphan_and_drift(self.graph, removed_concepts=["linear-algebra"])
        missing_ids = {m["id"] for m in report["missing_definitions"]}
        self.assertIn("missing-calculus-topic", missing_ids)

        orphan_ids = {o["id"] for o in report["orphan_concepts"]}
        self.assertIn("orphan-history-note", orphan_ids)

        impact = report["drift_impact"]["linear-algebra"]
        self.assertTrue(impact["exists"])
        self.assertIn("backpropagation", impact["downstream_concepts"])
        self.assertIn("ch03_backpropagation.tex", impact["affected_files"])

    def test_cycle_detection_and_notebook_parsing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "ch01_a.md").write_text(
                "<!-- @concept: alpha | Alpha -->\n<!-- @requires: beta -->\n",
                encoding="utf-8",
            )
            nb = {
                "cells": [
                    {
                        "cell_type": "markdown",
                        "source": [
                            "# Chapter 2\n",
                            "<!-- @concept: beta | Beta -->\n",
                            "<!-- @requires: alpha -->\n",
                        ],
                    },
                    {
                        "cell_type": "code",
                        "source": ["def helper_fn(x):\n", "    return x * 2\n"],
                    },
                ],
                "metadata": {},
                "nbformat": 4,
                "nbformat_minor": 5,
            }
            (root / "ch02_b.ipynb").write_text(json.dumps(nb), encoding="utf-8")

            g = build_curriculum_graph(root)
            cycles = detect_cycles(g)
            self.assertEqual(len(cycles), 1)
            self.assertIn("helper-fn", g.concepts)

    def test_timeline_and_exports(self) -> None:
        tl = get_concept_timeline(self.graph, "gradient-descent")
        self.assertTrue(tl["found"])
        self.assertEqual(tl["timeline"]["introduced_at"]["chapter"], 2)
        self.assertGreaterEqual(len(tl["timeline"]["assessed_at"]), 1)

        mermaid = export_graph(self.graph, "mermaid")
        self.assertIn("flowchart TD", mermaid)
        self.assertIn("-->", mermaid)

        dot = export_graph(self.graph, "dot")
        self.assertIn("digraph CurriculumDAG", dot)

        as_json = export_graph(self.graph, "json")
        parsed = json.loads(as_json)
        self.assertIn("concepts", parsed)

    def test_cli_summary_exit_zero(self) -> None:
        rc = cli_main(["summary", str(SAMPLE_COURSE)])
        self.assertEqual(rc, 0)


if __name__ == "__main__":
    unittest.main()
