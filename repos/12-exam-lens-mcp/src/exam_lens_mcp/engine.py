"""Compute coverage-vs.-assessment heatmap across lectures, labs, and exams."""

from __future__ import annotations

import re
from collections import defaultdict
from pathlib import Path
from typing import Any

_EXTS = {".tex", ".md", ".markdown", ".py", ".java", ".js", ".ts"}
_CONCEPT_RE = re.compile(r"(?:%|//|#|<!--)\s*@(concept|uses|assesses)\s*:\s*([^\n>]+)", re.IGNORECASE)


def _infer_bucket(rel_path: str) -> str:
    low = rel_path.lower()
    if any(k in low for k in ("exam", "midterm", "final", "qcm", "quiz", "controle")):
        return "exam"
    if any(k in low for k in ("lab", "tp_", "/tp", "td_", "/td", "exercise", "homework")):
        return "lab"
    return "lecture"


def _slug(raw: str) -> str:
    head = raw.split("|", 1)[0].replace("-->", "").strip().lower()
    return re.sub(r"[^a-z0-9:_-]+", "-", head).strip("-")


def analyze_coverage_heatmap(course_dir: str | Path) -> dict[str, Any]:
    """Build lecture/lab/exam hit counts per concept and flag blind spots."""
    root = Path(course_dir).resolve()
    counts: dict[str, dict[str, int]] = defaultdict(lambda: {"lecture": 0, "lab": 0, "exam": 0})
    files_scanned = 0

    for path in sorted(root.rglob("*")):
        if not path.is_file() or path.suffix.lower() not in _EXTS:
            continue
        files_scanned += 1
        bucket = _infer_bucket(path.relative_to(root).as_posix())
        text = path.read_text(encoding="utf-8", errors="replace")
        for m in _CONCEPT_RE.finditer(text):
            for part in re.split(r"[,;]+", m.group(2)):
                cid = _slug(part)
                if cid:
                    counts[cid][bucket] += 1

    rows: list[dict[str, Any]] = []
    taught_never_tested: list[str] = []
    tested_never_practiced: list[str] = []
    tested_never_taught: list[str] = []

    for cid in sorted(counts):
        c = counts[cid]
        lec, lab, ex = c["lecture"], c["lab"], c["exam"]
        status = "aligned"
        if lec > 0 and ex == 0:
            status = "taught_never_tested"
            taught_never_tested.append(cid)
        elif ex > 0 and lec == 0:
            status = "tested_never_taught"
            tested_never_taught.append(cid)
        elif ex > 0 and lab == 0:
            status = "tested_never_practiced"
            tested_never_practiced.append(cid)
        rows.append({"concept": cid, "lecture": lec, "lab": lab, "exam": ex, "status": status})

    md = [
        "# Coverage vs. Assessment Heatmap",
        "",
        "| Concept | Lecture | Lab | Exam | Status |",
        "|---|---:|---:|---:|---|",
    ]
    for r in rows:
        md.append(f"| `{r['concept']}` | {r['lecture']} | {r['lab']} | {r['exam']} | {r['status']} |")

    alignment = (
        sum(1 for r in rows if r["status"] == "aligned") / len(rows)
        if rows else 1.0
    )
    return {
        "course_dir": str(root),
        "files_scanned": files_scanned,
        "concepts_total": len(rows),
        "alignment_score": round(alignment, 3),
        "taught_never_tested": taught_never_tested,
        "tested_never_practiced": tested_never_practiced,
        "tested_never_taught": tested_never_taught,
        "rows": rows,
        "markdown_heatmap": "\n".join(md),
    }
