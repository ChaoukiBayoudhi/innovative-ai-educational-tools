"""Curriculum Dependency & Drift MCP Server (Tool #1 of 12)."""

from .engine import (
    build_curriculum_graph,
    check_prerequisites,
    detect_cycles,
    detect_forward_references,
    detect_orphan_and_drift,
    export_graph,
    get_concept_timeline,
    summarize_graph,
)
from .models import ConceptNode, CurriculumGraph, ForwardReferenceIssue, Location, ParsedFileSummary

__all__ = [
    "ConceptNode",
    "CurriculumGraph",
    "ForwardReferenceIssue",
    "Location",
    "ParsedFileSummary",
    "build_curriculum_graph",
    "check_prerequisites",
    "detect_cycles",
    "detect_forward_references",
    "detect_orphan_and_drift",
    "export_graph",
    "get_concept_timeline",
    "summarize_graph",
]
