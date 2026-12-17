"""Core synchronization audit, diff generator, and lockfile verification engine."""

from __future__ import annotations

import difflib
import json
from collections import defaultdict
from pathlib import Path
from typing import Any

from .models import (
    AnchorBlock,
    AnchorDiffIssue,
    MissingAnchorRole,
    SyncReport,
    VersionDriftIssue,
)
from .scanner import normalize_content, scan_repository

DEFAULT_REQUIRED_ROLES = ("notes", "slides", "summary")


def _select_canonical_block(blocks: list[AnchorBlock]) -> AnchorBlock:
    """Pick the source-of-truth block: explicit [source], else role=='notes', else first block."""
    for b in blocks:
        if b.is_source:
            return b
    for b in blocks:
        if b.role == "notes":
            return b
    return blocks[0]


def _make_unified_diff(src: AnchorBlock, tgt: AnchorBlock) -> str:
    src_lines = normalize_content(src.content).splitlines()
    tgt_lines = normalize_content(tgt.content).splitlines()
    diff = difflib.unified_diff(
        tgt_lines,
        src_lines,
        fromfile=f"{tgt.file}:{tgt.start_line} (stale {tgt.role})",
        tofile=f"{src.file}:{src.start_line} (source {src.role})",
        lineterm="",
    )
    return "\n".join(diff)


def check_sync_status(
    course_dir: str | Path,
    required_roles: list[str] | tuple[str, ...] | None = None,
) -> SyncReport:
    """Analyze a course repository for stale anchors, missing companion roles, version drift, and glossary gaps."""
    root = Path(course_dir).resolve()
    if not root.exists() or not root.is_dir():
        raise FileNotFoundError(f"Course directory does not exist: {root}")

    files_scanned, blocks, global_versions, glossary = scan_repository(root)
    by_anchor: dict[str, list[AnchorBlock]] = defaultdict(list)
    for b in blocks:
        by_anchor[b.anchor_id].append(b)

    stale: list[AnchorDiffIssue] = []
    missing: list[MissingAnchorRole] = []
    expected_roles = tuple(r.lower() for r in (required_roles or DEFAULT_REQUIRED_ROLES))

    for aid in sorted(by_anchor):
        group = by_anchor[aid]
        canonical = _select_canonical_block(group)
        present_roles = {b.role for b in group}
        missing_roles = [r for r in expected_roles if r not in present_roles]
        if missing_roles:
            missing.append(
                MissingAnchorRole(
                    anchor_id=aid,
                    source_file=canonical.file,
                    missing_roles=missing_roles,
                )
            )

        for b in group:
            if b is canonical:
                continue
            reasons: list[str] = []
            if b.content_hash != canonical.content_hash:
                reasons.append("content_hash_mismatch")
            if canonical.formulas and b.formulas != canonical.formulas:
                reasons.append("formula_mismatch")
            if canonical.versions and b.versions != canonical.versions:
                reasons.append("version_mismatch")
            if reasons:
                stale.append(
                    AnchorDiffIssue(
                        anchor_id=aid,
                        source_file=canonical.file,
                        source_role=canonical.role,
                        source_hash=canonical.content_hash,
                        target_file=b.file,
                        target_role=b.role,
                        target_hash=b.content_hash,
                        reasons=reasons,
                        unified_diff=_make_unified_diff(canonical, b),
                    )
                )

    version_drift: list[VersionDriftIssue] = []
    for tech in sorted(global_versions):
        ver_map = global_versions[tech]
        if len(ver_map) > 1:
            version_drift.append(
                VersionDriftIssue(
                    technology=tech,
                    versions_found={ver: sorted(locs) for ver, locs in sorted(ver_map.items())},
                )
            )

    glossary_gaps: list[dict[str, Any]] = []
    glossary_en_low = {g.en.lower() for g in glossary if g.en and g.fr}
    for g in glossary:
        if not g.fr or g.fr in {"", "TBD", "TODO", "?"}:
            glossary_gaps.append({"en": g.en, "file": g.file, "line": g.line, "issue": "missing_fr_translation"})
    # Flag anchor IDs starting with "term:" missing from the glossary
    for aid in sorted(by_anchor):
        if aid.startswith("term:"):
            term_name = aid.split(":", 1)[1].replace("-", " ").lower()
            if term_name not in glossary_en_low:
                glossary_gaps.append({"en": term_name, "anchor_id": aid, "issue": "missing_from_glossary"})

    in_sync = not stale and not missing and not version_drift and not glossary_gaps
    return SyncReport(
        course_dir=str(root),
        files_scanned=files_scanned,
        anchors_total=len(by_anchor),
        anchor_blocks_total=len(blocks),
        in_sync=in_sync,
        stale_anchors=stale,
        missing_anchor_roles=missing,
        version_drift=version_drift,
        glossary_entries_count=len(glossary),
        glossary_gaps=glossary_gaps,
    )


def generate_sync_diff(course_dir: str | Path, anchor_id: str | None = None) -> list[dict[str, Any]]:
    """Return targeted diffs for stale anchors (optionally filtered to one anchor_id)."""
    report = check_sync_status(course_dir)
    issues = report.stale_anchors
    if anchor_id:
        issues = [i for i in issues if i.anchor_id == anchor_id]
    return [i.to_dict() for i in issues]


def save_lockfile(course_dir: str | Path, lock_path: str | Path | None = None) -> Path:
    """Snapshot all canonical anchor hashes into a lockfile for CI drift checks."""
    root = Path(course_dir).resolve()
    _, blocks, _, _ = scan_repository(root)
    by_anchor: dict[str, list[AnchorBlock]] = defaultdict(list)
    for b in blocks:
        by_anchor[b.anchor_id].append(b)

    snapshot: dict[str, dict[str, Any]] = {}
    for aid in sorted(by_anchor):
        canon = _select_canonical_block(by_anchor[aid])
        snapshot[aid] = {
            "source_file": canon.file,
            "source_role": canon.role,
            "hash": canon.content_hash,
            "versions": canon.versions,
            "formulas": canon.formulas,
        }

    out = Path(lock_path) if lock_path else (root / ".course-sync.lock.json")
    out.write_text(json.dumps({"anchors": snapshot}, indent=2), encoding="utf-8")
    return out


def verify_against_lockfile(course_dir: str | Path, lock_path: str | Path | None = None) -> dict[str, Any]:
    """Compare current canonical anchors against a previously saved lockfile."""
    root = Path(course_dir).resolve()
    lp = Path(lock_path) if lock_path else (root / ".course-sync.lock.json")
    if not lp.exists():
        raise FileNotFoundError(f"Lockfile not found: {lp}")

    expected = json.loads(lp.read_text(encoding="utf-8")).get("anchors", {})
    _, blocks, _, _ = scan_repository(root)
    by_anchor: dict[str, list[AnchorBlock]] = defaultdict(list)
    for b in blocks:
        by_anchor[b.anchor_id].append(b)

    changed: list[dict[str, Any]] = []
    removed: list[str] = []
    added: list[str] = []

    for aid, meta in sorted(expected.items()):
        if aid not in by_anchor:
            removed.append(aid)
            continue
        canon = _select_canonical_block(by_anchor[aid])
        if canon.content_hash != meta.get("hash"):
            changed.append(
                {
                    "anchor_id": aid,
                    "source_file": canon.file,
                    "old_hash": meta.get("hash"),
                    "new_hash": canon.content_hash,
                }
            )
    for aid in sorted(by_anchor):
        if aid not in expected:
            added.append(aid)

    return {
        "lockfile": str(lp),
        "clean": not changed and not removed and not added,
        "changed_anchors": changed,
        "removed_anchors": removed,
        "added_anchors": added,
    }
