"""Single-Source Pedagogical Sync Engine MCP Server (Tool #3 of 12)."""

from .engine import (
    check_sync_status,
    generate_sync_diff,
    save_lockfile,
    verify_against_lockfile,
)
from .models import (
    AnchorBlock,
    AnchorDiffIssue,
    GlossaryEntry,
    MissingAnchorRole,
    SyncReport,
    VersionDriftIssue,
)

__all__ = [
    "AnchorBlock",
    "AnchorDiffIssue",
    "GlossaryEntry",
    "MissingAnchorRole",
    "SyncReport",
    "VersionDriftIssue",
    "check_sync_status",
    "generate_sync_diff",
    "save_lockfile",
    "verify_against_lockfile",
]
