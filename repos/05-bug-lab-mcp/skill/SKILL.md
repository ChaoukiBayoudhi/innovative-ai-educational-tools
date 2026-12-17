---
name: bug-lab-builder
description: Build verified debugging labs by deterministically injecting targeted bugs into clean projects and confirming each fault fails only its intended test objective.
---

# Controlled Fault-Injection Lab Builder

Use this skill whenever creating a **debugging, code-review, or security-audit lab** from a working reference codebase.

## Workflow

1. Inspect categories with `tool_list_fault_catalog()`.
2. Write a deterministic `faults.json` manifest mapping each defect (`search_text` → `replace_text`) to its `learning_objective` and `expected_failing_tests`.
3. Call `tool_verify_fault_injection(project_dir, test_file, fault_spec_json)` and confirm `all_isolated: true`.
4. Call `tool_build_student_lab(project_dir, fault_spec_json, output_dir)` to emit `student_project/`, `LAB_SHEET.md`, and `INSTRUCTOR_KEY.json`.
