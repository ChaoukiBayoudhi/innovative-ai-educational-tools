---
name: slide-pacing-linter
description: Audit Beamer/LaTeX, Markdown/Marp, or PPTX lecture decks for intrinsic cognitive load, new terms per minute, spoken pacing vs. lecture duration, drop-off zones, and slide split/checkpoint placements.
---

# Slide Pacing & Cognitive Load Linter

Use this skill whenever you **generate, edit, or review** lecture presentations before teaching.

## Workflow

1. **Run the full pacing audit**
   - Call `tool_analyze_deck_pacing(deck_path, target_minutes, wpm=130)` to check pacing status (`under_budget`, `on_target`, `overrun`), average load, and theory-to-example ratio.

2. **Inspect overload & drop-off zones**
   - Call `tool_find_overload_zones(deck_path, target_minutes)` and prioritize fixing every `overload` slide (score >= 80) and consecutive high-load run.

3. **Apply split & checkpoint recommendations**
   - Call `tool_suggest_splits_and_checkpoints(deck_path, target_minutes)` to split dense equation/code/bullet slides and insert 2-minute active-learning checkpoints every ~12 minutes.

4. **Re-audit before finalizing**
   - Run `tool_export_pacing_report(deck_path, fmt="markdown")` and include the pacing summary with the final deck.
