---
name: cbm-calibration-grader
description: Score quizzes with Certainty-Based Marking (CBM) and Brier scores to distinguish calibrated mastery from lucky guesses and dangerous misconceptions.
---

# CBM Calibration Grader

1. Collect `(item_id, correct, certainty_level 1-3 or confidence_prob 0-1)`.
2. Call `tool_score_cbm_responses(responses)` and prioritize reviewing every `dangerous_misconception` item first.
