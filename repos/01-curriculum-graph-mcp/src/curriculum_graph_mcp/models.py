"""Data models for curriculum-graph-mcp."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass(frozen=True)
class Location:
    """Exact location of a concept event inside a course repository."""

    file: str
    line: int
    chapter: int
    chapter_title: str
    section: str = ""
    role: str = "lecture"  # lecture | slides | lab | exam | qcm | notes | code

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class ConceptNode:
    """A concept tracked across the curriculum dependency graph."""

    id: str
    title: str
    kind: str = "concept"  # concept | label | definition | theorem | lemma | symbol
    introduced_at: Location | None = None
    definitions: list[Location] = field(default_factory=list)
    references: list[Location] = field(default_factory=list)
    assessments: list[Location] = field(default_factory=list)
    prerequisites: list[str] = field(default_factory=list)
    aliases: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title,
            "kind": self.kind,
            "introduced_at": self.introduced_at.to_dict() if self.introduced_at else None,
            "definitions": [loc.to_dict() for loc in self.definitions],
            "references": [loc.to_dict() for loc in self.references],
            "assessments": [loc.to_dict() for loc in self.assessments],
            "prerequisites": sorted(set(self.prerequisites)),
            "aliases": sorted(set(self.aliases)),
        }


@dataclass(frozen=True)
class ForwardReferenceIssue:
    """A concept/label used or required before it is formally introduced."""

    concept_id: str
    concept_title: str
    used_at: Location
    introduced_at: Location
    reason: str  # requires | reference | assessment | latex_ref | wikilink
    severity: str = "warning"

    def to_dict(self) -> dict[str, Any]:
        return {
            "concept_id": self.concept_id,
            "concept_title": self.concept_title,
            "used_at": self.used_at.to_dict(),
            "introduced_at": self.introduced_at.to_dict(),
            "reason": self.reason,
            "severity": self.severity,
        }


@dataclass(frozen=True)
class ParsedFileSummary:
    """Summary of one parsed file in the course repository."""

    file: str
    chapter: int
    chapter_title: str
    role: str
    concepts_defined: list[str]
    concepts_required: list[str]
    concepts_assessed: list[str]
    references: list[str]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class CurriculumGraph:
    """Complete parsed curriculum DAG and extracted file metadata."""

    course_dir: str
    files: list[ParsedFileSummary] = field(default_factory=list)
    concepts: dict[str, ConceptNode] = field(default_factory=dict)
    edges: list[tuple[str, str]] = field(default_factory=list)  # (prerequisite, dependent)

    def to_dict(self) -> dict[str, Any]:
        return {
            "course_dir": self.course_dir,
            "files": [f.to_dict() for f in self.files],
            "concepts": {cid: node.to_dict() for cid, node in sorted(self.concepts.items())},
            "edges": [{"from": src, "to": dst} for src, dst in sorted(set(self.edges))],
        }
