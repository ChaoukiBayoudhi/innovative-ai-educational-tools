---
name: lab-forge-auditor
description: Generate calibrated starter labs, verify grading test suites with misconception-targeted AST mutants, and audit lab prompts for zero-shot AI resistance.
---

# Lab Forge & AI-Resistance Auditor

Use this skill whenever you **design, scaffold, or grade** a programming lab or practical assignment.

## Workflow

1. **Scaffold starter code** via `tool_generate_scaffold(solution_path, difficulty="medium")`.
2. **Stress-test the grading suite** via `tool_run_mutation_audit(solution_path, test_path)` and add targeted assertions for every `survived` misconception mutant.
3. **Audit the lab prompt** via `tool_audit_ai_resistance(lab_prompt, solution_path)` and apply redesign proposals when `copy_paste_risk` is `high`.
