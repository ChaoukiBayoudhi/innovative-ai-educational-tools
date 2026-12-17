from __future__ import annotations

import re
from pathlib import Path
from typing import Any

_IMG_MD = re.compile(r"!\[([^\]]*)\]\(([^)]+)\)")
_IMG_HTML = re.compile(r"<img\b([^>]*)>", re.I)
_ALT = re.compile(r'alt\s*=\s*["\'](.*?)["\']', re.I)
_HEADING_MD = re.compile(r"^(#{1,6})\s+", re.M)
_FONT_SIZE = re.compile(r"font-size\s*:\s*(\d+)px", re.I)


def _scan_text(path: Path, text: str, min_font_px: int) -> list[dict[str, Any]]:
    findings: list[dict[str, Any]] = []
    rel = str(path)
    for m in _IMG_MD.finditer(text):
        if not m.group(1).strip():
            findings.append(
                {"file": rel, "rule": "missing_alt_text", "detail": m.group(2), "severity": "high"}
            )
    for m in _IMG_HTML.finditer(text):
        alt = _ALT.search(m.group(1))
        if alt is None or not alt.group(1).strip():
            findings.append(
                {"file": rel, "rule": "missing_alt_text", "detail": "html img", "severity": "high"}
            )
    headings = _HEADING_MD.findall(text)
    levels = [len(h) for h in headings]
    for i in range(1, len(levels)):
        if levels[i] > levels[i - 1] + 1:
            findings.append(
                {
                    "file": rel,
                    "rule": "heading_skip",
                    "detail": f"h{levels[i - 1]} -> h{levels[i]}",
                    "severity": "medium",
                }
            )
    if path.suffix == ".tex" and "\\includegraphics" in text:
        if "\\caption" not in text and "alt=" not in text.lower():
            findings.append(
                {
                    "file": rel,
                    "rule": "tex_figure_without_caption",
                    "detail": "includegraphics",
                    "severity": "medium",
                }
            )
    for m in _FONT_SIZE.finditer(text):
        if int(m.group(1)) < min_font_px:
            findings.append(
                {
                    "file": rel,
                    "rule": "font_size_below_min",
                    "detail": m.group(0),
                    "severity": "low",
                }
            )
    if re.search(r"color\s*:\s*#(ccc|ddd|eee|fff)", text, re.I):
        findings.append(
            {
                "file": rel,
                "rule": "low_contrast_color_suspect",
                "detail": "light gray/white text",
                "severity": "high",
            }
        )
    if "$$" in text or "\\begin{equation}" in text:
        if not re.search(r"(math|equation).*aria|alttext|\\alt", text, re.I):
            findings.append(
                {
                    "file": rel,
                    "rule": "math_alt_missing",
                    "detail": "equations without alt/aria hint",
                    "severity": "medium",
                }
            )
    return findings


def audit_accessibility(course_dir: str, min_font_px: int = 12) -> dict[str, Any]:
    """Scan .md/.tex/.html under course_dir for common structural accessibility issues."""
    root = Path(course_dir)
    if not root.exists():
        raise ValueError(f"course_dir not found: {course_dir}")
    findings: list[dict[str, Any]] = []
    files = 0
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        if path.suffix.lower() not in {".md", ".tex", ".html", ".htm"}:
            continue
        files += 1
        text = path.read_text(encoding="utf-8", errors="ignore")
        findings.extend(_scan_text(path, text, min_font_px))
    high = sum(1 for f in findings if f["severity"] == "high")
    return {
        "course_dir": str(root),
        "files_scanned": files,
        "finding_count": len(findings),
        "high_severity": high,
        "udl_pass": high == 0 and files > 0,
        "findings": findings,
        "min_font_px": min_font_px,
    }