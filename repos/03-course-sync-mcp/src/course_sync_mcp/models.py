"""Data models for course-sync-mcp."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass(frozen=True)
class AnchorBlock:
    """One occurrence of a semantic anchor block inside a course artifact."""

    anchor_id: str
    file: str
    role: str  # notes | slides | summary | glossary | lab | qcm
    start_line: int
    end_line: int
    is_source: bool
    content: str
    content_hash: str
    formulas: list[str] = field(default_factory=list)
    versions: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class AnchorDiffIssue:
    """A stale companion block whose content, formula, or version diverges from its source."""

    anchor_id: str
    source_file: str
    source_role: str
    source_hash: str
    target_file: str
    target_role: str
    target_hash: str
    reasons: list[str]
    unified_diff: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class VersionDriftIssue:
    """A framework, language, or library referenced with conflicting versions across the repo."""

    technology: str
    versions_found: dict[str, list[str]]  # version -> list of "file:line"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class MissingAnchorRole:
    """An anchor present in a source-of-truth artifact but missing from an expected companion role."""

    anchor_id: str
    source_file: str
    missing_roles: list[str]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class GlossaryEntry:
    """A bilingual EN/FR glossary entry extracted from a course glossary file."""

    en: str
    fr: str
    file: str
    line: int

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class SyncReport:
    """Complete pedagogical synchronization report for a course repository."""

    course_dir: str
    files_scanned: int
    anchors_total: int
    anchor_blocks_total: int
    in_sync: bool
    stale_anchors: list[AnchorDiffIssue] = field(default_factory=list)
    missing_anchor_roles: list[MissingAnchorRole] = field(default_factory=list)
    version_drift: list[VersionDriftIssue] = field(default_factory=list)
    glossary_entries_count: int = 0
    glossary_gaps: list[dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "course_dir": self.course_dir,
            "files_scanned": self.files_scanned,
            "anchors_total": self.anchors_total,
            "anchor_blocks_total": self.anchor_blocks_total,
            "in_sync": self.in_sync,
            "stale_anchors": [s.to_dict() for s in self.stale_anchors],
            "missing_anchor_roles": [m.to_dict() for m in self.missing_anchor_roles],
            "version_drift": [v.to_dict() for v in self.version_drift],
            "glossary_entries_count": self.glossary_entries_count,
            "glossary_gaps": self.glossary_gaps,
        }
