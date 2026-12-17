"""Parsers for LaTeX/Beamer, Markdown, Jupyter notebooks, and source code."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

from .models import Location

SUPPORTED_EXTENSIONS = {".tex", ".md", ".markdown", ".ipynb", ".py", ".java", ".js", ".ts"}

IGNORED_DIRS = {
    ".git",
    "__pycache__",
    ".pytest_cache",
    "node_modules",
    ".venv",
    "venv",
    "dist",
    "build",
    ".mypy_cache",
}

_CHAPTER_NUM_RE = re.compile(
    r"(?:^|[/_\-\s])(?:ch(?:ap(?:ter)?)?|chap|week|lecture|module|lab|tp|td|exam)?\s*0*(\d+)(?:[/_\-\s.]|$)",
    re.IGNORECASE,
)

_ANNOTATION_RE = re.compile(
    r"(?:%|//|#|<!--)\s*@(chapter|role|concept|requires|assesses|uses|title)\s*:\s*(.*?)(?:-->)?\s*$",
    re.IGNORECASE,
)

_TEX_SECTION_RE = re.compile(r"\\(?:sub)*section\*?\{([^}]+)\}")
_TEX_FRAME_RE = re.compile(r"\\begin\{frame\}(?:\[[^\]]*\])?(?:\{([^}]+)\})?")
_TEX_LABEL_RE = re.compile(r"\\label\{([^}]+)\}")
_TEX_REF_RE = re.compile(r"\\(?:eq|c|C|auto|page|name)?ref\{([^}]+)\}")
_TEX_ENV_RE = re.compile(r"\\begin\{(definition|theorem|lemma|proposition)\}(?:\[([^\]]+)\])?")

_MD_HEADING_RE = re.compile(r"^(#{1,4})\s+(.+?)\s*$")
_MD_WIKILINK_RE = re.compile(r"\[\[([^\]|]+)(?:\|[^\]]+)?\]\]")
_FRONTMATTER_RE = re.compile(r"^---\s*\n(.*?)\n---\s*\n", re.DOTALL)

_CODE_DEF_RE = re.compile(r"^\s*(?:async\s+)?(?:def|class)\s+([A-Za-z_][A-Za-z0-9_]*)")
_JAVA_JS_DEF_RE = re.compile(
    r"^\s*(?:export\s+)?(?:public\s+|private\s+|protected\s+)?(?:class|interface|function)\s+([A-Za-z_][A-Za-z0-9_]*)"
)


def slugify(value: str) -> str:
    """Normalize a concept identifier or title into a lowercase hyphenated slug."""
    cleaned = value.strip().lower()
    cleaned = re.sub(r"[^a-z0-9:_\-\s]+", "", cleaned)
    cleaned = re.sub(r"[\s_]+", "-", cleaned)
    cleaned = re.sub(r"-{2,}", "-", cleaned).strip("-")
    return cleaned


def infer_role(rel_path: str) -> str:
    """Infer pedagogical role of a file from its path and filename."""
    lower = rel_path.lower()
    if any(k in lower for k in ("exam", "midterm", "final", "controle", "ds_")):
        return "exam"
    if any(k in lower for k in ("qcm", "quiz", "mcq")):
        return "qcm"
    if any(k in lower for k in ("lab", "tp_", "/tp", "td_", "/td", "exercise", "homework", "starter")):
        return "lab"
    if any(k in lower for k in ("slide", "beamer", "deck", "presentation")):
        return "slides"
    if any(k in lower for k in ("summary", "cheat", "digest", "recap")):
        return "notes"
    if lower.endswith((".py", ".java", ".js", ".ts")):
        return "code"
    return "lecture"


def infer_chapter_number(rel_path: str, fallback: int) -> int:
    """Extract chapter/order integer from filename or relative path."""
    name = Path(rel_path).name
    match = _CHAPTER_NUM_RE.search(name)
    if match:
        return int(match.group(1))
    match_full = _CHAPTER_NUM_RE.search(rel_path)
    if match_full:
        return int(match_full.group(1))
    role = infer_role(rel_path)
    if role == "exam":
        return 900 + fallback
    if role == "qcm":
        return 800 + fallback
    return fallback


def _split_concept_list(raw: str) -> list[str]:
    return [slugify(item) for item in re.split(r"[,;]+", raw) if slugify(item)]


def _parse_concept_decl(raw: str) -> tuple[str, str]:
    if "|" in raw:
        cid, title = raw.split("|", 1)
        cid_slug = slugify(cid)
        return cid_slug, title.strip() or cid_slug
    cid_slug = slugify(raw)
    title = raw.strip().replace("-", " ").replace("_", " ").title() if "-" in cid_slug else raw.strip()
    return cid_slug, title or cid_slug


@dataclass
class RawEvent:
    event_type: str  # define | require | reference | assess
    concept_id: str
    title: str
    kind: str
    location: Location
    reason: str = "reference"


@dataclass
class ParsedDocument:
    rel_path: str
    chapter: int
    chapter_title: str
    role: str
    events: list[RawEvent] = field(default_factory=list)
    prereq_edges: list[tuple[str, str]] = field(default_factory=list)


def _parse_frontmatter(text: str) -> tuple[dict[str, object], int]:
    """Parse minimal YAML frontmatter without external dependencies."""
    match = _FRONTMATTER_RE.match(text)
    if not match:
        return {}, 0
    block = match.group(1)
    line_offset = text[: match.end()].count("\n")
    meta: dict[str, object] = {}
    current_key: str | None = None
    for raw_line in block.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("- ") and current_key:
            meta.setdefault(current_key, [])
            if isinstance(meta[current_key], list):
                meta[current_key].append(line[2:].strip().strip("'\""))
            continue
        if ":" in line:
            key, val = line.split(":", 1)
            key = key.strip().lower()
            val = val.strip()
            current_key = key
            if val.startswith("[") and val.endswith("]"):
                items = [v.strip().strip("'\"") for v in val[1:-1].split(",") if v.strip()]
                meta[key] = items
            elif val:
                meta[key] = val.strip("'\"")
            else:
                meta[key] = []
    return meta, line_offset


def parse_course_file(file_path: Path, course_root: Path, fallback_order: int) -> ParsedDocument:
    """Parse a single supported course file into concept events."""
    rel_path = file_path.relative_to(course_root).as_posix()
    suffix = file_path.suffix.lower()
    raw_text = file_path.read_text(encoding="utf-8", errors="replace")

    if suffix == ".ipynb":
        return _parse_notebook(raw_text, rel_path, fallback_order)

    role = infer_role(rel_path)
    chapter = infer_chapter_number(rel_path, fallback_order)
    chapter_title = file_path.stem.replace("_", " ").replace("-", " ").strip()
    lines = raw_text.splitlines()
    start_line = 1
    meta: dict[str, object] = {}

    if suffix in {".md", ".markdown"}:
        meta, line_offset = _parse_frontmatter(raw_text)
        if "chapter" in meta:
            try:
                chapter = int(str(meta["chapter"]))
            except ValueError:
                pass
        if "role" in meta and isinstance(meta["role"], str):
            role = meta["role"].lower()
        if "title" in meta and isinstance(meta["title"], str):
            chapter_title = meta["title"]
        lines = raw_text.splitlines()[line_offset:]
        start_line = line_offset + 1

    doc = ParsedDocument(rel_path=rel_path, chapter=chapter, chapter_title=chapter_title, role=role)
    fm_defined: list[str] = []
    fm_required: list[str] = []

    def make_loc(line_no: int, section: str) -> Location:
        return Location(
            file=rel_path,
            line=line_no,
            chapter=doc.chapter,
            chapter_title=doc.chapter_title,
            section=section,
            role=doc.role,
        )

    # Apply frontmatter metadata first (Markdown)
    if meta:
        fm_loc = make_loc(1, "frontmatter")
        for key, ev_type, kind, reason in (
            ("concepts", "define", "concept", "define"),
            ("requires", "require", "concept", "requires"),
            ("assesses", "assess", "concept", "assessment"),
        ):
            val = meta.get(key)
            if isinstance(val, list):
                items = [str(x) for x in val]
            elif isinstance(val, str):
                items = [x.strip() for x in val.split(",") if x.strip()]
            else:
                items = []
            for item in items:
                if ev_type == "define":
                    cid, title = _parse_concept_decl(item)
                    if cid:
                        doc.events.append(RawEvent("define", cid, title, kind, fm_loc, reason))
                        fm_defined.append(cid)
                else:
                    cid = slugify(item)
                    if cid:
                        doc.events.append(RawEvent(ev_type, cid, item, kind, fm_loc, reason))
                        if ev_type == "require":
                            fm_required.append(cid)

    # First pass for file-level @chapter / @role / @title directives
    for line in lines:
        ann = _ANNOTATION_RE.search(line)
        if not ann:
            continue
        directive = ann.group(1).lower()
        payload = ann.group(2).strip()
        if directive == "chapter":
            try:
                doc.chapter = int(payload)
            except ValueError:
                pass
        elif directive == "role":
            doc.role = payload.lower()
        elif directive == "title" and payload:
            doc.chapter_title = payload

    current_section = ""
    pending_env_kind: str | None = None
    pending_env_title: str | None = None
    active_concepts: list[str] = list(fm_defined)

    for idx, line in enumerate(lines, start=start_line):
        ann = _ANNOTATION_RE.search(line)
        if ann:
            directive = ann.group(1).lower()
            payload = ann.group(2).strip()
            loc = make_loc(idx, current_section)
            if directive == "concept":
                cid, title = _parse_concept_decl(payload)
                if cid:
                    doc.events.append(RawEvent("define", cid, title, "concept", loc, "define"))
                    active_concepts = [cid]
            elif directive == "requires":
                reqs = _split_concept_list(payload)
                for req in reqs:
                    doc.events.append(RawEvent("require", req, req, "concept", loc, "requires"))
                    for target in active_concepts:
                        if target != req:
                            doc.prereq_edges.append((req, target))
            elif directive == "uses":
                for ref in _split_concept_list(payload):
                    doc.events.append(RawEvent("reference", ref, ref, "concept", loc, "reference"))
            elif directive == "assesses":
                for item in _split_concept_list(payload):
                    doc.events.append(RawEvent("assess", item, item, "concept", loc, "assessment"))

        if suffix == ".tex":
            sec_m = _TEX_SECTION_RE.search(line)
            if sec_m:
                current_section = sec_m.group(1).strip()
            frame_m = _TEX_FRAME_RE.search(line)
            if frame_m and frame_m.group(1):
                current_section = frame_m.group(1).strip()
            env_m = _TEX_ENV_RE.search(line)
            if env_m:
                pending_env_kind = env_m.group(1).lower()
                pending_env_title = env_m.group(2).strip() if env_m.group(2) else None
            lbl_m = _TEX_LABEL_RE.search(line)
            if lbl_m:
                raw_lbl = lbl_m.group(1).strip()
                lbl_id = slugify(raw_lbl)
                if lbl_id:
                    kind = pending_env_kind or "label"
                    title = pending_env_title or raw_lbl
                    doc.events.append(RawEvent("define", lbl_id, title, kind, make_loc(idx, current_section), "define"))
                pending_env_kind = None
                pending_env_title = None
            for ref_m in _TEX_REF_RE.finditer(line):
                raw_ref = ref_m.group(1).strip()
                ref_id = slugify(raw_ref)
                if ref_id:
                    doc.events.append(
                        RawEvent("reference", ref_id, raw_ref, "label", make_loc(idx, current_section), "latex_ref")
                    )

        elif suffix in {".md", ".markdown"}:
            hd_m = _MD_HEADING_RE.match(line)
            if hd_m:
                current_section = hd_m.group(2).strip()
                if hd_m.group(1) == "#" and not meta.get("title"):
                    doc.chapter_title = current_section
            for wl_m in _MD_WIKILINK_RE.finditer(line):
                target = wl_m.group(1).strip()
                target_id = slugify(target)
                if target_id:
                    doc.events.append(
                        RawEvent("reference", target_id, target, "concept", make_loc(idx, current_section), "wikilink")
                    )

        elif suffix == ".py":
            def_m = _CODE_DEF_RE.match(line)
            if def_m:
                sym = def_m.group(1)
                if not sym.startswith("_"):
                    sym_id = slugify(sym)
                    doc.events.append(RawEvent("define", sym_id, sym, "symbol", make_loc(idx, sym), "define"))
                    current_section = sym

        elif suffix in {".java", ".js", ".ts"}:
            def_m = _JAVA_JS_DEF_RE.match(line)
            if def_m:
                sym = def_m.group(1)
                sym_id = slugify(sym)
                doc.events.append(RawEvent("define", sym_id, sym, "symbol", make_loc(idx, sym), "define"))
                current_section = sym

    # Link ONLY frontmatter prerequisites to frontmatter defined concepts (not inline @requires)
    for req in fm_required:
        for defined in fm_defined:
            if req != defined and (req, defined) not in doc.prereq_edges:
                doc.prereq_edges.append((req, defined))

    return doc


def _parse_notebook(raw_text: str, rel_path: str, fallback_order: int) -> ParsedDocument:
    """Parse a Jupyter notebook (.ipynb) by inspecting markdown and code cells."""
    role = infer_role(rel_path)
    chapter = infer_chapter_number(rel_path, fallback_order)
    chapter_title = Path(rel_path).stem.replace("_", " ").replace("-", " ").strip()
    doc = ParsedDocument(rel_path=rel_path, chapter=chapter, chapter_title=chapter_title, role=role)

    try:
        nb = json.loads(raw_text)
    except json.JSONDecodeError:
        return doc

    cells = nb.get("cells", [])
    current_section = ""
    active_concepts: list[str] = []

    for cell_idx, cell in enumerate(cells, start=1):
        cell_type = cell.get("cell_type", "")
        source = cell.get("source", [])
        if isinstance(source, list):
            lines = [str(s).rstrip("\n") for s in source]
        else:
            lines = str(source).splitlines()

        for line in lines:
            loc = Location(
                file=rel_path,
                line=cell_idx,
                chapter=doc.chapter,
                chapter_title=doc.chapter_title,
                section=current_section or f"cell-{cell_idx}",
                role=doc.role,
            )
            ann = _ANNOTATION_RE.search(line)
            if ann:
                directive = ann.group(1).lower()
                payload = ann.group(2).strip()
                if directive == "chapter":
                    try:
                        doc.chapter = int(payload)
                    except ValueError:
                        pass
                elif directive == "role":
                    doc.role = payload.lower()
                elif directive == "title" and payload:
                    doc.chapter_title = payload
                elif directive == "concept":
                    cid, title = _parse_concept_decl(payload)
                    if cid:
                        doc.events.append(RawEvent("define", cid, title, "concept", loc, "define"))
                        active_concepts = [cid]
                elif directive == "requires":
                    for req in _split_concept_list(payload):
                        doc.events.append(RawEvent("require", req, req, "concept", loc, "requires"))
                        for target in active_concepts:
                            if target != req:
                                doc.prereq_edges.append((req, target))
                elif directive == "uses":
                    for ref in _split_concept_list(payload):
                        doc.events.append(RawEvent("reference", ref, ref, "concept", loc, "reference"))
                elif directive == "assesses":
                    for item in _split_concept_list(payload):
                        doc.events.append(RawEvent("assess", item, item, "concept", loc, "assessment"))

            if cell_type == "markdown":
                hd_m = _MD_HEADING_RE.match(line)
                if hd_m:
                    current_section = hd_m.group(2).strip()
                for wl_m in _MD_WIKILINK_RE.finditer(line):
                    target = wl_m.group(1).strip()
                    tid = slugify(target)
                    if tid:
                        doc.events.append(RawEvent("reference", tid, target, "concept", loc, "wikilink"))
            elif cell_type == "code":
                def_m = _CODE_DEF_RE.match(line)
                if def_m and not def_m.group(1).startswith("_"):
                    sym = def_m.group(1)
                    doc.events.append(RawEvent("define", slugify(sym), sym, "symbol", loc, "define"))

    return doc


def discover_course_files(course_dir: Path) -> list[Path]:
    """Recursively discover supported course files in deterministic sorted order."""
    files: list[Path] = []
    for path in sorted(course_dir.rglob("*")):
        if not path.is_file():
            continue
        if any(part in IGNORED_DIRS for part in path.parts):
            continue
        if path.suffix.lower() in SUPPORTED_EXTENSIONS:
            files.append(path)
    return files
