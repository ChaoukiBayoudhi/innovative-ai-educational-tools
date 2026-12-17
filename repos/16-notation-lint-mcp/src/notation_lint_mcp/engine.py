"""Detect overloaded math symbols and notation drift across LaTeX/Markdown chapters."""

from __future__ import annotations

import re
from collections import defaultdict
from pathlib import Path
from typing import Any

# Explicit annotation: % @symbol: \lambda | regularization penalty
_SYMBOL_RE = re.compile(
    r"(?:%|//|#|<!--)\s*@symbol\s*:\s*([^|\n]+)\|\s*([^\n>]+)",
    re.IGNORECASE,
)
_INLINE_LET_RE = re.compile(
    r"\b(?:where|let)\s+\$([A-Za-z\\]+(?:_\{?[A-Za-z0-9]+\}?)?)\$\s+(?:is|denotes|represents)\s+([^.,;\n]{3,60})",
    re.IGNORECASE,
)


def _norm_meaning(raw: str) -> str:
    return re.sub(r"\s+", " ", raw.replace("-->", "").strip().lower()).strip(" .")


def lint_notation(course_dir: str | Path) -> dict[str, Any]:
    """Scan .tex and .md files to detect symbol overloading / notation collisions."""
    root = Path(course_dir).resolve()
    registry: dict[str, dict[str, list[str]]] = defaultdict(lambda: defaultdict(list))
    files_scanned = 0

    for fp in sorted(root.rglob("*")):
        if not fp.is_file() or fp.suffix.lower() not in {".tex", ".md", ".markdown"}:
            continue
        files_scanned += 1
        rel = fp.relative_to(root).as_posix()
        text = fp.read_text(encoding="utf-8", errors="replace")
        for line_no, line in enumerate(text.splitlines(), start=1):
            for m in _SYMBOL_RE.finditer(line):
                sym = m.group(1).strip()
                meaning = _norm_meaning(m.group(2))
                registry[sym][meaning].append(f"{rel}:{line_no}")
            for m in _INLINE_LET_RE.finditer(line):
                sym = m.group(1).strip()
                meaning = _norm_meaning(m.group(2))
                registry[sym][meaning].append(f"{rel}:{line_no}")

    collisions: list[dict[str, Any]] = []
    for sym in sorted(registry):
        meanings = registry[sym]
        if len(meanings) > 1:
            collisions.append({
                "symbol": sym,
                "meanings_count": len(meanings),
                "meanings": {k: v for k, v in sorted(meanings.items())},
            })

    return {
        "course_dir": str(root),
        "files_scanned": files_scanned,
        "symbols_tracked": len(registry),
        "collisions_count": len(collisions),
        "consistent": len(collisions) == 0,
        "collisions": collisions,
        "symbol_table": {sym: sorted(meanings.keys()) for sym, meanings in sorted(registry.items())},
    }
