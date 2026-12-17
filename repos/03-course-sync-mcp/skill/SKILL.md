---
name: course-sync-guard
description: Keep course notes, slides, exam summaries, labs, QCMs, and bilingual EN/FR glossaries synchronized via semantic anchors, content hashes, version-drift checks, and targeted unified diffs.
---

# Course Sync Guard

Use this skill whenever you **update a formula, definition, architecture, or framework version** in any course repository with multiple companion artifacts.

## Workflow

1. **Audit current sync state**
   - Call `tool_check_sync_status(course_dir)` before editing.
2. **After modifying a source-of-truth block (`notes` or `[source]`)**
   - Call `tool_generate_sync_diff(course_dir)` to inspect every stale slide, summary sheet, lab, and QCM copy.
   - Update stale companions and resolve any `version_drift` or `glossary_gaps`.
3. **Lock verified state**
   - Call `tool_save_sync_lockfile(course_dir)` once `in_sync` is `true`.

## Anchor Syntax

- LaTeX: `% @anchor: id role=slides` ... `% @end-anchor: id`
- Markdown: `<!-- @anchor: id role=notes source -->` ... `<!-- @end-anchor: id -->`
- Code: `# @anchor: id role=lab` ... `# @end-anchor: id`
