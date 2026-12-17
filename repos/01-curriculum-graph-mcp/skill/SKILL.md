---
name: curriculum-graph-guard
description: Verify concept prerequisites, forward references, and revision drift in a course repository before authoring or editing lecture slides, course notes, labs, QCMs, or exams.
---

# Curriculum Graph Guard

Use this skill whenever you are asked to **write, edit, reorder, or review** teaching materials inside a multi-file course repository (LaTeX/Beamer, Markdown, Jupyter notebooks, or lab code).

## Workflow

1. **Build the live graph first**
   - Call `tool_build_curriculum_graph(course_dir)` before proposing edits or drafting a new chapter, lab, or exam.
   - Review counts for forward references, missing definitions, cycles, and orphan concepts.

2. **Before introducing or using a concept**
   - Call `tool_check_prerequisites(course_dir, concept, target_chapter)` for each core concept you plan to teach or test.
   - If a prerequisite is introduced *after* `target_chapter` or is missing entirely, either add a prerequisite recap box or move the dependency earlier.

3. **Before deleting, renaming, or refactoring a concept**
   - Call `tool_detect_orphan_and_drift(course_dir, removed_concepts=[...])`.
   - Update every affected chapter, slide frame, lab, and exam question together.

4. **After authoring or reordering**
   - Re-run `tool_detect_forward_references(course_dir)` to confirm zero unintended forward references were introduced.
   - Optionally call `tool_export_graph(course_dir, fmt="mermaid")` to produce a visual dependency map.

## Annotation Convention

- LaTeX: `% @concept: slug | Display Name`, `% @requires: slug1, slug2`, `% @assesses: slug1`
- Markdown: `<!-- @concept: slug | Display Name -->`, `<!-- @requires: slug1, slug2 -->`
- Python: `# @concept: slug | Display Name`, `# @requires: slug1, slug2`
