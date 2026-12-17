"""Structural and equation parity checker for bilingual EN/FR courses (LaTeX/Beamer/Markdown)."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

_FRAME_RE = re.compile(r"\\begin\{frame\}")
_EQ_RE = re.compile(r"\$\$.*?\$\$|\\begin\{(?:equation|align)\*?\}", re.DOTALL)
_CODE_RE = re.compile(r"```[a-zA-Z0-9_+-]*\n|\\begin\{(?:lstlisting|minted|verbatim)\}")
_SEC_RE = re.compile(r"\\(?:sub)*section\*?\{|^(?:#{1,3})\s+", re.MULTILINE)
_EX_RE = re.compile(r"\b(?:exercise|exercice|question|lab|tp)\b", re.IGNORECASE)


def _stats(text: str) -> dict[str, int]:
    return {
        "frames": len(_FRAME_RE.findall(text)),
        "sections": len(_SEC_RE.findall(text)),
        "equations": len(_EQ_RE.findall(text)),
        "code_blocks": len(_CODE_RE.findall(text)),
        "exercise_markers": len(_EX_RE.findall(text)),
    }


def audit_bilingual_parity(
    en_path: str | Path,
    fr_path: str | Path,
    glossary: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Compare EN and FR editions for structural parity and required bilingual term usage."""
    en_text = Path(en_path).read_text(encoding="utf-8", errors="replace")
    fr_text = Path(fr_path).read_text(encoding="utf-8", errors="replace")
    en_s = _stats(en_text)
    fr_s = _stats(fr_text)

    deltas = {k: fr_s[k] - en_s[k] for k in en_s}
    mismatches = [k for k, d in deltas.items() if d != 0]

    term_issues: list[dict[str, str]] = []
    if glossary:
        en_low, fr_low = en_text.lower(), fr_text.lower()
        for en_term, fr_term in sorted(glossary.items()):
            if en_term.lower() in en_low and fr_term.lower() not in fr_low:
                term_issues.append({"en_term": en_term, "expected_fr_term": fr_term, "issue": "missing_fr_equivalent"})

    parity_ok = len(mismatches) == 0 and len(term_issues) == 0
    return {
        "en_file": str(Path(en_path).resolve()),
        "fr_file": str(Path(fr_path).resolve()),
        "parity_ok": parity_ok,
        "en_counts": en_s,
        "fr_counts": fr_s,
        "deltas_fr_minus_en": deltas,
        "structural_mismatches": mismatches,
        "term_issues": term_issues,
    }
