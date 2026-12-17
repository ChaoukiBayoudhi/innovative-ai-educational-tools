"""Data models for slide-pacing-mcp."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass
class SlideContent:
    """Raw extracted slide content before cognitive-load scoring."""

    index: int
    title: str
    raw_text: str
    prose_text: str
    equation_count: int = 0
    display_equations: int = 0
    code_lines: int = 0
    code_tokens: int = 0
    bullet_count: int = 0
    has_visual: bool = False
    candidate_terms: list[str] = field(default_factory=list)
    slide_type: str = "theory"  # title | theory | worked_example | exercise | visual | recap | transition
    speaker_notes_words: int = 0


@dataclass
class SlideMetrics:
    """Computed cognitive load and pacing metrics for a single slide."""

    index: int
    title: str
    slide_type: str
    word_count: int
    equation_count: int
    display_equations: int
    code_lines: int
    code_tokens: int
    bullet_count: int
    has_visual: bool
    new_terms: list[str]
    new_terms_per_minute: float
    estimated_seconds: float
    cognitive_load_score: float  # 0..100
    severity: str  # low | optimal | heavy | overload
    flags: list[str]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class DropOffZone:
    """A run of slides where learner attention or working memory is likely to degrade."""

    start_slide: int
    end_slide: int
    slide_count: int
    reason: str
    avg_load: float
    suggestion: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class SplitSuggestion:
    """Actionable recommendation to split an overloaded slide."""

    slide_index: int
    slide_title: str
    reason: str
    recommended_parts: int
    suggested_break_hint: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class CheckpointSuggestion:
    """Recommended 2-minute active-learning checkpoint insertion."""

    after_slide: int
    slide_title: str
    elapsed_minutes: float
    duration_minutes: int
    reason: str
    prompt_template: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class DeckPacingReport:
    """Full pacing and cognitive-load report for a presentation deck."""

    file_path: str
    format: str
    target_minutes: float
    wpm: float
    slide_count: int
    total_estimated_minutes: float
    pace_delta_minutes: float  # positive = overrun, negative = slack
    pace_status: str  # under_budget | on_target | overrun
    avg_cognitive_load: float
    overload_count: int
    heavy_count: int
    theory_slides: int
    example_or_exercise_slides: int
    theory_to_example_ratio: float | None
    slides: list[SlideMetrics]
    drop_off_zones: list[DropOffZone]
    split_suggestions: list[SplitSuggestion]
    checkpoint_suggestions: list[CheckpointSuggestion]

    def to_dict(self) -> dict[str, Any]:
        return {
            "file_path": self.file_path,
            "format": self.format,
            "target_minutes": self.target_minutes,
            "wpm": self.wpm,
            "slide_count": self.slide_count,
            "total_estimated_minutes": round(self.total_estimated_minutes, 2),
            "pace_delta_minutes": round(self.pace_delta_minutes, 2),
            "pace_status": self.pace_status,
            "avg_cognitive_load": round(self.avg_cognitive_load, 1),
            "overload_count": self.overload_count,
            "heavy_count": self.heavy_count,
            "theory_slides": self.theory_slides,
            "example_or_exercise_slides": self.example_or_exercise_slides,
            "theory_to_example_ratio": (
                round(self.theory_to_example_ratio, 2)
                if self.theory_to_example_ratio is not None
                else None
            ),
            "slides": [s.to_dict() for s in self.slides],
            "drop_off_zones": [z.to_dict() for z in self.drop_off_zones],
            "split_suggestions": [sp.to_dict() for sp in self.split_suggestions],
            "checkpoint_suggestions": [cp.to_dict() for cp in self.checkpoint_suggestions],
        }
