---
name: exam-isomorph-verifier
description: Generate structurally equivalent parametric exam variants (A/B/C/...) and verify identical step count, non-degeneracy, uniqueness, and exact numerical cleanliness.
---

# Isomorphic Parametric Exam Verifier

Use this skill whenever creating **multi-version exams** to prevent Variant B from accidentally being harder or producing messy fractions.

## Workflow

1. List templates with `tool_list_exam_templates()`.
2. Generate and verify with `tool_generate_isomorphic_variants(template_id, count=3, seed=42)`.
3. Confirm `isomorphic: true` and all four checks pass (`same_step_count`, `unique_prompts`, `clean_numbers`, `balanced_complexity`).
4. Export to LaTeX with `tool_export_variants_latex(template_id, count=3, seed=42)`.
