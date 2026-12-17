"""Multi-format scanner for semantic anchors, formulas, versions, and bilingual glossaries."""

from __future__ import annotations

import hashlib
import json
import re
from collections import defaultdict
from pathlib import Path

from .models import AnchorBlock, GlossaryEntry

SUPPORTED_EXTENSIONS = {".tex", ".md", ".markdown", ".py", ".java", ".js", ".ts", ".json", ".yaml", ".yml"}
IGNORED_DIRS = {".git", "__pycache__", ".pytest_cache", "node_modules", ".venv", "venv", "dist", "build"}

_ANCHOR_START_RE = re.compile(
    r"(?:%|//|#|<!--)\s*@anchor\s*:\s*([A-Za-z0-9_.\-:]+)(.*?)(?:-->)?\s*$",
    re.IGNORECASE,
)
_ANCHOR_END_RE = re.compile(
    r"(?:%|//|#|<!--)\s*@end-anchor\s*:\s*([A-Za-z0-9_.\-:]+)(?:\s*-->)?\s*$",
    re.IGNORECASE,
)
_ROLE_OPT_RE = re.compile(r"\brole\s*=\s*([a-zA-Z]+)", re.IGNORECASE)
_SOURCE_OPT_RE = re.compile(r"\bsource\b", re.IGNORECASE)

_FORMULA_RE = re.compile(r"\$\$(.*?)\$\$|\$([^$\n]+)\$|\\\[(.*?)\\\]", re.DOTALL)

# Common teaching-stack version patterns (e.g. "Python 3.13", "Django 6.1.3", "Spring Boot 4.1.2")
_VERSION_RE = re.compile(
    r"\b(Python|Django|DRF|Spring Boot|Spring Cloud|Java|JDK|Keycloak|PostgreSQL|React|Angular|Node\.js|Node|FastAPI|PyTorch|TensorFlow|LangChain|LangGraph)\s+v?(\d+\.\d+(?:\.\d+)?)\b",
    re.IGNORECASE,
)

# Bilingual glossary patterns: "EN: ... | FR: ..." or markdown table "| English | French |"
_GLOSSARY_PAIR_RE = re.compile(
    r"EN\s*:\s*([^|\n]+?)\s*\|\s*FR\s*:\s*([^\n]+)",
    re.IGNORECASE,
)
_MD_TABLE_ROW_RE = re.compile(r"^\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*(?:\|.*)?$")


def infer_role(rel_path: str) -> str:
    low = rel_path.lower()
    if "glossary" in low or "glossaire" in low or "terminolog" in low:
        return "glossary"
    if any(k in low for k in ("summary", "cheat", "digest", "recap", "fiche")):
        return "summary"
    if any(k in low for k in ("slide", "beamer", "deck", "presentation")):
        return "slides"
    if any(k in low for k in ("qcm", "quiz", "mcq", "exam", "midterm", "final")):
        return "qcm"
    if any(k in low for k in ("lab", "tp_", "/tp", "td_", "/td", "starter", "exercise")):
        return "lab"
    return "notes"


def normalize_content(text: str) -> str:
    """Normalize whitespace and strip pure comment markers for stable cross-format hashing."""
    lines = []
    for raw in text.splitlines():
        s = raw.strip()
        if not s:
            continue
        lines.append(re.sub(r"\s+", " ", s))
    return "\n".join(lines)


def hash_content(text: str) -> str:
    return hashlib.sha256(normalize_content(text).encode("utf-8")).hexdigest()[:16]


def extract_formulas(text: str) -> list[str]:
    out: list[str] = []
    for m in _FORMULA_RE.finditer(text):
        f = next((g for g in m.groups() if g is not None), "").strip()
        norm = re.sub(r"\s+", " ", f)
        if norm:
            out.append(norm)
    return sorted(set(out))


def extract_versions(text: str) -> list[str]:
    found: list[str] = []
    for m in _VERSION_RE.finditer(text):
        found.append(f"{m.group(1)} {m.group(2)}")
    return sorted(set(found))


def discover_files(course_dir: Path) -> list[Path]:
    files: list[Path] = []
    for path in sorted(course_dir.rglob("*")):
        if not path.is_file():
            continue
        if any(part in IGNORED_DIRS for part in path.parts):
            continue
        if path.name.endswith(".lock.json"):
            continue
        if path.suffix.lower() in SUPPORTED_EXTENSIONS:
            files.append(path)
    return files


def scan_repository(
    course_dir: Path,
) -> tuple[int, list[AnchorBlock], dict[str, dict[str, list[str]]], list[GlossaryEntry]]:
    """Scan all supported files for anchors, global versions, and glossary entries."""
    files = discover_files(course_dir)
    blocks: list[AnchorBlock] = []
    # tech_lower -> version -> list["file:line"]
    global_versions: dict[str, dict[str, list[str]]] = defaultdict(lambda: defaultdict(list))
    glossary: list[GlossaryEntry] = []

    for fp in files:
        rel = fp.relative_to(course_dir).as_posix()
        default_role = infer_role(rel)
        text = fp.read_text(encoding="utf-8", errors="replace")
        lines = text.splitlines()

        # Global version tracking
        for line_no, line in enumerate(lines, start=1):
            for vm in _VERSION_RE.finditer(line):
                tech = vm.group(1).lower()
                ver = vm.group(2)
                global_versions[tech][ver].append(f"{rel}:{line_no}")

        # Glossary extraction
        if default_role == "glossary":
            if fp.suffix.lower() == ".json":
                try:
                    data = json.loads(text)
                    if isinstance(data, dict):
                        for en_k, fr_v in data.items():
                            glossary.append(GlossaryEntry(en=str(en_k).strip(), fr=str(fr_v).strip(), file=rel, line=1))
                except json.JSONDecodeError:
                    pass
            else:
                for line_no, line in enumerate(lines, start=1):
                    pm = _GLOSSARY_PAIR_RE.search(line)
                    if pm:
                        glossary.append(
                            GlossaryEntry(en=pm.group(1).strip(), fr=pm.group(2).strip(), file=rel, line=line_no)
                        )
                        continue
                    tm = _MD_TABLE_ROW_RE.match(line.strip())
                    if tm:
                        left, right = tm.group(1).strip(), tm.group(2).strip()
                        if left.lower() in {"en", "english", "term", "terme"} or set(left) <= {"-", ":"}:
                            continue
                        glossary.append(GlossaryEntry(en=left, fr=right, file=rel, line=line_no))

        # Anchor block extraction (supports nested different IDs cleanly)
        open_anchors: dict[str, tuple[int, str, bool, list[str]]] = {}
        for line_no, line in enumerate(lines, start=1):
            start_m = _ANCHOR_START_RE.search(line)
            if start_m:
                aid = start_m.group(1).strip()
                opts = start_m.group(2) or ""
                role_m = _ROLE_OPT_RE.search(opts)
                role = role_m.group(1).lower() if role_m else default_role
                is_source = bool(_SOURCE_OPT_RE.search(opts))
                open_anchors[aid] = (line_no, role, is_source, [])
                continue

            end_m = _ANCHOR_END_RE.search(line)
            if end_m:
                aid = end_m.group(1).strip()
                if aid in open_anchors:
                    s_line, role, is_source, buf = open_anchors.pop(aid)
                    body = "\n".join(buf)
                    blocks.append(
                        AnchorBlock(
                            anchor_id=aid,
                            file=rel,
                            role=role,
                            start_line=s_line,
                            end_line=line_no,
                            is_source=is_source,
                            content=body,
                            content_hash=hash_content(body),
                            formulas=extract_formulas(body),
                            versions=extract_versions(body),
                        )
                    )
                continue

            for aid in open_anchors:
                open_anchors[aid][3].append(line)

    return len(files), blocks, global_versions, glossary
