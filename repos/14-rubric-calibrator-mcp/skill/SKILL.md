---
name: rubric-calibrator
description: Verify grading rubric precision and measure human-vs-human or AI-vs-human inter-rater reliability (Cohen's kappa & QWK).
---

# Rubric Calibrator

1. Run `tool_audit_rubric_ambiguity(criteria)` and replace vague adjectives with observable counts/thresholds.
2. Run `tool_compute_inter_rater_reliability(rater_a, rater_b)` on anchor submissions and target QWK >= 0.80.
