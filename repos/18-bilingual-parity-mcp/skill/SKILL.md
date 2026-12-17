---
name: bilingual-parity-auditor
description: Verify 1-to-1 frame, section, equation, code-block, and terminology parity between English and French editions of a course.
---

# Bilingual Parity Auditor

1. Call `tool_audit_bilingual_parity(en_path, fr_path, glossary)`.
2. Fix every entry in `structural_mismatches` and `term_issues` until `parity_ok` is `true`.
