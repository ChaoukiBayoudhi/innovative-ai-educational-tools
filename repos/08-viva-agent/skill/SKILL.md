---
name: viva-oral-defense
description: Run targeted 5-minute oral-defense exams or adaptive Socratic self-study dialogues on student code/reports, rejecting buzzwords and flagging the Illusion of Competence.
---

# Viva Oral-Defense Protocol

1. Call `tool_generate_viva_script(submission_path, duration_minutes=5)`.
2. Ask one question at a time; require the learner's confidence rating (`1-5`) before giving feedback.
3. Call `tool_evaluate_defense_answer(answer_text, self_confidence)`.
4. If `illusion_of_competence_flag` is `true`, ask the `next_socratic_probe` and demand a concrete counterexample before moving on.
