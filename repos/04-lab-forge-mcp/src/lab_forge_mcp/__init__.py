"""Adversarial Lab Forge & AI-Resistance Auditor MCP Server (Tool #4 of 12)."""

from .engine import (
    audit_ai_resistance,
    generate_misconception_mutants,
    generate_scaffold,
    run_mutation_audit,
)
from .models import AiResistanceReport, MutantResult, MutationAuditReport, ScaffoldResult

__all__ = [
    "AiResistanceReport",
    "MutantResult",
    "MutationAuditReport",
    "ScaffoldResult",
    "audit_ai_resistance",
    "generate_misconception_mutants",
    "generate_scaffold",
    "run_mutation_audit",
]
