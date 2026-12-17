"""Core cognitive-load scoring, drop-off zone detection, and pacing linter engine."""

from __future__ import annotations

import csv
import io
import json
from pathlib import Path

from .models import (
    CheckpointSuggestion,
    DeckPacingReport,
    DropOffZone,
    SlideMetrics,
    SplitSuggestion,
)
from .parsers import parse_deck


def _classify_severity(score: float) -> str:
    if score >= 80:
        return "overload"
    if score >= 60:
        return "heavy"
    if score >= 25:
        return "optimal"
    return "low"


def analyze_deck(
    deck_path: str | Path,
    target_minutes: float = 60.0,
    wpm: float = 130.0,
) -> DeckPacingReport:
    """Analyze a slide deck for cognitive load, pacing, drop-off zones, and checkpoints."""
    fmt, raw_slides = parse_deck(deck_path)
    seen_terms: set[str] = set()
    metrics: list[SlideMetrics] = []

    for sc in raw_slides:
        word_count = len(sc.prose_text.split())
        new_terms: list[str] = []
        for term in sc.candidate_terms:
            key = term.lower()
            if key not in seen_terms:
                seen_terms.add(key)
                new_terms.append(term)

        # Estimate spoken duration in seconds (prose + notes + reading/explanation buffers)
        spoken_words = max(word_count, sc.speaker_notes_words)
        base_sec = (spoken_words / max(wpm, 60.0)) * 60.0
        eq_sec = sc.display_equations * 35.0 + (sc.equation_count - sc.display_equations) * 8.0
        code_sec = sc.code_lines * 5.0
        visual_sec = 25.0 if sc.has_visual else 0.0
        min_sec = 15.0 if sc.slide_type in {"title", "transition"} else 35.0
        estimated_sec = max(min_sec, base_sec + eq_sec + code_sec + visual_sec)

        new_terms_per_min = (len(new_terms) / (estimated_sec / 60.0)) if estimated_sec > 0 else 0.0

        # Intrinsic cognitive load score (0..100)
        word_pts = min(35.0, (word_count / 120.0) * 35.0)
        eq_pts = min(35.0, sc.display_equations * 12.0 + (sc.equation_count - sc.display_equations) * 3.0)
        code_pts = min(55.0, (sc.code_tokens / 120.0) * 40.0 + max(0, sc.code_lines - 8) * 1.8)
        term_pts = min(20.0, len(new_terms) * 5.0)
        bullet_pts = min(15.0, max(0, sc.bullet_count - 4) * 3.5)
        score = min(100.0, round(word_pts + eq_pts + code_pts + term_pts + bullet_pts, 1))
        severity = _classify_severity(score)

        flags: list[str] = []
        if word_count > 100:
            flags.append("high_word_count")
        if sc.display_equations >= 2:
            flags.append("dense_equations")
        if sc.code_lines >= 15 or sc.code_tokens >= 80:
            flags.append("dense_code")
        if len(new_terms) >= 4:
            flags.append("term_spike")
        if sc.bullet_count >= 7:
            flags.append("bullet_wall")

        metrics.append(
            SlideMetrics(
                index=sc.index,
                title=sc.title,
                slide_type=sc.slide_type,
                word_count=word_count,
                equation_count=sc.equation_count,
                display_equations=sc.display_equations,
                code_lines=sc.code_lines,
                code_tokens=sc.code_tokens,
                bullet_count=sc.bullet_count,
                has_visual=sc.has_visual,
                new_terms=new_terms,
                new_terms_per_minute=round(new_terms_per_min, 2),
                estimated_seconds=round(estimated_sec, 1),
                cognitive_load_score=score,
                severity=severity,
                flags=flags,
            )
        )

    total_est_min = sum(m.estimated_seconds for m in metrics) / 60.0
    delta_min = total_est_min - target_minutes
    if delta_min > 5.0:
        pace_status = "overrun"
    elif delta_min < -10.0:
        pace_status = "under_budget"
    else:
        pace_status = "on_target"

    avg_load = sum(m.cognitive_load_score for m in metrics) / len(metrics) if metrics else 0.0
    overload_count = sum(1 for m in metrics if m.severity == "overload")
    heavy_count = sum(1 for m in metrics if m.severity == "heavy")
    theory_slides = sum(1 for m in metrics if m.slide_type == "theory")
    ex_slides = sum(1 for m in metrics if m.slide_type in {"worked_example", "exercise"})
    ratio = (theory_slides / ex_slides) if ex_slides > 0 else None

    drop_off_zones = _detect_drop_off_zones(metrics)
    split_suggestions = _suggest_splits(metrics)
    checkpoint_suggestions = _suggest_checkpoints(metrics)

    return DeckPacingReport(
        file_path=str(Path(deck_path).resolve()),
        format=fmt,
        target_minutes=target_minutes,
        wpm=wpm,
        slide_count=len(metrics),
        total_estimated_minutes=total_est_min,
        pace_delta_minutes=delta_min,
        pace_status=pace_status,
        avg_cognitive_load=avg_load,
        overload_count=overload_count,
        heavy_count=heavy_count,
        theory_slides=theory_slides,
        example_or_exercise_slides=ex_slides,
        theory_to_example_ratio=ratio,
        slides=metrics,
        drop_off_zones=drop_off_zones,
        split_suggestions=split_suggestions,
        checkpoint_suggestions=checkpoint_suggestions,
    )


def _detect_drop_off_zones(slides: list[SlideMetrics]) -> list[DropOffZone]:
    zones: list[DropOffZone] = []

    run: list[SlideMetrics] = []
    for s in slides:
        if s.severity in {"heavy", "overload"}:
            run.append(s)
        else:
            if len(run) >= 2:
                zones.append(
                    DropOffZone(
                        start_slide=run[0].index,
                        end_slide=run[-1].index,
                        slide_count=len(run),
                        reason="consecutive_high_load",
                        avg_load=round(sum(x.cognitive_load_score for x in run) / len(run), 1),
                        suggestion="Insert a worked example, visual analogy, or 2-minute active checkpoint inside this stretch.",
                    )
                )
            run = []
    if len(run) >= 2:
        zones.append(
            DropOffZone(
                start_slide=run[0].index,
                end_slide=run[-1].index,
                slide_count=len(run),
                reason="consecutive_high_load",
                avg_load=round(sum(x.cognitive_load_score for x in run) / len(run), 1),
                suggestion="Insert a worked example, visual analogy, or 2-minute active checkpoint inside this stretch.",
            )
        )

    theory_run: list[SlideMetrics] = []
    for s in slides:
        if s.slide_type == "theory":
            theory_run.append(s)
        else:
            if len(theory_run) >= 5:
                zones.append(
                    DropOffZone(
                        start_slide=theory_run[0].index,
                        end_slide=theory_run[-1].index,
                        slide_count=len(theory_run),
                        reason="long_theory_stretch_no_example",
                        avg_load=round(sum(x.cognitive_load_score for x in theory_run) / len(theory_run), 1),
                        suggestion="Break up theory with a concrete worked example or think-pair-share question.",
                    )
                )
            theory_run = []
    if len(theory_run) >= 5:
        zones.append(
            DropOffZone(
                start_slide=theory_run[0].index,
                end_slide=theory_run[-1].index,
                slide_count=len(theory_run),
                reason="long_theory_stretch_no_example",
                avg_load=round(sum(x.cognitive_load_score for x in theory_run) / len(theory_run), 1),
                suggestion="Break up theory with a concrete worked example or think-pair-share question.",
            )
        )

    zones.sort(key=lambda z: (z.start_slide, z.end_slide))
    return zones


def _suggest_splits(slides: list[SlideMetrics]) -> list[SplitSuggestion]:
    suggestions: list[SplitSuggestion] = []
    for s in slides:
        if s.severity != "overload" and "dense_code" not in s.flags and len(s.flags) < 2:
            continue
        if s.display_equations >= 2 and s.word_count >= 50:
            parts = 2
            hint = "Part 1: intuition & concept framing; Part 2: formal equations & term legend."
        elif s.code_lines >= 15:
            parts = 2 if s.code_lines < 30 else 3
            hint = "Split code into logical stages (setup -> core loop -> output/trace) with highlighted diffs."
        elif s.bullet_count >= 7:
            parts = 2
            hint = f"Group the {s.bullet_count} bullets into 2 thematic slides of 3-4 items each."
        else:
            parts = 2
            hint = "Separate definition/concepts from example/implications."
        suggestions.append(
            SplitSuggestion(
                slide_index=s.index,
                slide_title=s.title,
                reason=", ".join(s.flags) if s.flags else "high_cognitive_load",
                recommended_parts=parts,
                suggested_break_hint=hint,
            )
        )
    return suggestions


def _suggest_checkpoints(slides: list[SlideMetrics], interval_minutes: float = 12.0) -> list[CheckpointSuggestion]:
    checkpoints: list[CheckpointSuggestion] = []
    elapsed_since_cp = 0.0
    total_elapsed = 0.0
    for s in slides:
        total_elapsed += s.estimated_seconds / 60.0
        elapsed_since_cp += s.estimated_seconds / 60.0
        if s.slide_type == "exercise":
            elapsed_since_cp = 0.0
            continue
        should_insert = elapsed_since_cp >= interval_minutes or (
            s.severity == "overload" and elapsed_since_cp >= 6.0
        )
        if should_insert and s.slide_type not in {"title", "recap"}:
            reason = (
                "immediately_after_overload_slide"
                if s.severity == "overload"
                else f"pacing_interval_{int(interval_minutes)}min"
            )
            checkpoints.append(
                CheckpointSuggestion(
                    after_slide=s.index,
                    slide_title=s.title,
                    elapsed_minutes=round(total_elapsed, 1),
                    duration_minutes=2,
                    reason=reason,
                    prompt_template=(
                        f"Quick check (2 min): Ask learners to explain one key idea from "
                        f"'{s.title}' in their own words or predict what changes if one assumption fails."
                    ),
                )
            )
            elapsed_since_cp = 0.0
    return checkpoints


def export_report(report: DeckPacingReport, fmt: str = "markdown") -> str:
    """Export a DeckPacingReport as markdown, json, or csv."""
    fmt_lower = fmt.lower().strip()
    if fmt_lower == "json":
        return json.dumps(report.to_dict(), indent=2)

    if fmt_lower == "csv":
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(
            [
                "slide",
                "title",
                "type",
                "words",
                "equations",
                "code_lines",
                "new_terms",
                "est_seconds",
                "load_score",
                "severity",
                "flags",
            ]
        )
        for s in report.slides:
            writer.writerow(
                [
                    s.index,
                    s.title,
                    s.slide_type,
                    s.word_count,
                    s.equation_count,
                    s.code_lines,
                    len(s.new_terms),
                    s.estimated_seconds,
                    s.cognitive_load_score,
                    s.severity,
                    ";".join(s.flags),
                ]
            )
        return buf.getvalue()

    lines = [
        "# Pacing & Cognitive Load Report",
        "",
        f"- **Deck**: `{Path(report.file_path).name}` ({report.format})",
        f"- **Slides**: {report.slide_count} | **Estimated Time**: {report.total_estimated_minutes:.1f} min / {report.target_minutes:.0f} min ({report.pace_status}, delta: {report.pace_delta_minutes:+.1f} min)",
        f"- **Avg Cognitive Load**: {report.avg_cognitive_load:.1f}/100 ({report.overload_count} overload, {report.heavy_count} heavy)",
        f"- **Theory / Example Slides**: {report.theory_slides} theory vs {report.example_or_exercise_slides} worked example/exercise"
        + (f" (ratio {report.theory_to_example_ratio:.2f}:1)" if report.theory_to_example_ratio is not None else " (no examples!)"),
        "",
        "## Per-Slide Metrics",
        "",
        "| # | Title | Type | Words | Eq | Code | New Terms | Est (s) | Load | Severity |",
        "|---:|---|---|---:|---:|---:|---:|---:|---:|---|",
    ]
    for s in report.slides:
        lines.append(
            f"| {s.index} | {s.title} | {s.slide_type} | {s.word_count} | {s.equation_count} | "
            f"{s.code_lines} | {len(s.new_terms)} | {s.estimated_seconds:.0f} | {s.cognitive_load_score:.1f} | {s.severity} |"
        )
    if report.drop_off_zones:
        lines.extend(["", "## Drop-Off Zones"])
        for z in report.drop_off_zones:
            lines.append(f"- Slides {z.start_slide}-{z.end_slide} ({z.reason}, avg load {z.avg_load}): {z.suggestion}")
    if report.split_suggestions:
        lines.extend(["", "## Split Suggestions"])
        for sp in report.split_suggestions:
            lines.append(f"- Slide {sp.slide_index} ({sp.slide_title}) -> {sp.recommended_parts} parts: {sp.suggested_break_hint}")
    if report.checkpoint_suggestions:
        lines.extend(["", "## Active-Learning Checkpoints"])
        for cp in report.checkpoint_suggestions:
            lines.append(f"- After slide {cp.after_slide} ({cp.elapsed_minutes:.1f} min): {cp.prompt_template}")
    return "\n".join(lines)
