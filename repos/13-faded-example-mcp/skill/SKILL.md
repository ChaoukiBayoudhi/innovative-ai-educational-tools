---
name: faded-example-sequencer
description: Convert worked solutions into calibrated L0-L4 backward/forward faded ladders matched to learner prior mastery.
---

# Faded Worked-Example Sequencer

1. Call `tool_recommend_fade_level(prior_mastery)`.
2. Call `tool_generate_faded_sequence(problem_title, steps, direction='backward')`.
3. Deliver the matching stage so novices aren't overloaded and advanced learners don't hit expertise reversal.
