---
name: notation-collision-lint
description: Detect overloaded math symbols and notation drift across multi-chapter LaTeX/Markdown courses before publishing slides or exams.
---

# Notation Collision Linter

1. Annotate key symbols with `% @symbol: \lambda | regularization penalty` or natural prose (`where $\lambda$ denotes ...`).
2. Call `tool_lint_notation(course_dir)` and resolve every collision in `collisions`.
