---
name: deep-probe-transfer
description: Move learners past recall QCMs with assumption-perturbation probes and a 2D Surface Recall vs. Transfer Depth mastery vector.
---

# Deep Probe Transfer Tester

1. After a learner scores >=70% on recall, call `tool_generate_perturbations(concept, constraint, assumption)`.
2. Grade responses on causal transfer (`0.0..1.0`).
3. Call `tool_compute_mastery_vector(records)` and target every `fragile_recall` concept.
