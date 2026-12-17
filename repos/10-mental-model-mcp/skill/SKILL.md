---
name: mental-model-diff
description: Extract a learner's causal mental model from free text and diff it against the instructor reference DAG to pinpoint reversed or missing dependencies.
---

# Mental-Model Diff Skill

1. Prompt the learner to explain how the system works in causal steps.
2. Call `tool_diff_mental_models(reference_edges, learner_text)`.
3. Remediate `reversed_edges` first, then `missing_edges`, using the `mermaid_diff` visual.
