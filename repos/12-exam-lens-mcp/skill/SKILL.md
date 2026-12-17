---
name: exam-lens-heatmap
description: Audit constructive alignment across lectures, labs, and exams to detect over-taught/untested concepts and under-practiced exam problems.
---

# Exam Lens Heatmap

1. Call `tool_analyze_coverage_heatmap(course_dir)` before finalizing a midterm or final exam.
2. Add bridge exercises for `tested_never_practiced` concepts and trim or test `taught_never_tested` concepts.
