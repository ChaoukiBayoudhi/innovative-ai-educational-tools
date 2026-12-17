"""Parsers for Beamer/LaTeX (.tex), Markdown/Marp (.md), and PowerPoint (.pptx) decks."""

from __future__ import annotations

import re
from pathlib import Path

from .models import SlideContent

_TEX_FRAME_BLOCK_RE = re.compile(
    r"\\begin\{frame\}(?:\[[^\]]*\])?(?:\{([^}]*)\})?(.*?)\\end\{frame\}",
    re.DOTALL,
)
_TEX_FRAMETITLE_RE = re.compile(r"\\frametitle\{([^}]*)\}")
_TEX_CODE_ENV_RE = re.compile(
    r"\\begin\{(lstlisting|minted|verbatim|semiverbatim)\}(?:\[[^\]]*\])?(?:\{[^}]*\})?(.*?)\\end\{\1\}",
    re.DOTALL,
)
_TEX_DISPLAY_MATH_RE = re.compile(
    r"(\\\[.*?\\\]|\\begin\{(equation\*?|align\*?|gather\*?|multline\*?)\}.*?\\end\{\2\})",
    re.DOTALL,
)
_TEX_INLINE_MATH_RE = re.compile(r"(?<!\\)\$(?!\$)(.+?)(?<!\\)\$", re.DOTALL)
_TEX_VISUAL_RE = re.compile(r"\\(includegraphics|begin\{tikzpicture\}|begin\{axis\}|input\{.*tikz)")
_TEX_TERM_RE = re.compile(r"\\(?:textbf|emph|textsc)\{([^{}]+)\}")
_TEX_DEF_ENV_RE = re.compile(r"\\begin\{definition\}(?:\[([^\]]+)\])?")
_TEX_NOTE_RE = re.compile(r"\\note\{([^{}]*)\}")
_TEX_ITEM_RE = re.compile(r"\\item\b")
_TEX_CMD_RE = re.compile(r"\\[a-zA-Z]+\*?(?:\[[^\]]*\])?")

_MD_FRONTMATTER_RE = re.compile(r"^---\s*\n(.*?)\n---\s*\n", re.DOTALL)
_MD_FENCED_CODE_RE = re.compile(r"```[a-zA-Z0-9_+-]*\n(.*?)```", re.DOTALL)
_MD_INLINE_CODE_RE = re.compile(r"`([^`\n]+)`")
_MD_DISPLAY_MATH_RE = re.compile(r"\$\$(.*?)\$\$", re.DOTALL)
_MD_INLINE_MATH_RE = re.compile(r"(?<!\$)\$(?!\$)([^$\n]+?)(?<!\$)\$(?!\$)")
_MD_BULLET_RE = re.compile(r"^\s*(?:[-*+]|\d+\.)\s+", re.MULTILINE)
_MD_HEADING_RE = re.compile(r"^\s*#{1,3}\s+(.+?)\s*$", re.MULTILINE)
_MD_VISUAL_RE = re.compile(r"!\[[^\]]*\]\([^)]+\)|<img\b|<svg\b|```mermaid")
_MD_TERM_RE = re.compile(r"\*\*([^*]+)\*\*")

_TOKEN_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]*|\d+|==|!=|<=|>=|->|[+\-*/=<>(){}\[\].,:;]")
_STOPWORDS = {
    "note",
    "example",
    "summary",
    "recap",
    "key",
    "important",
    "warning",
    "tip",
    "step",
    "steps",
    "result",
    "definition",
    "theorem",
    "question",
    "answer",
    "agenda",
    "outline",
    "overview",
}


def _strip_tex_comments(text: str) -> str:
    lines = []
    for line in text.splitlines():
        out = []
        escaped = False
        for ch in line:
            if ch == "%" and not escaped:
                break
            out.append(ch)
            escaped = ch == "\\" and not escaped
        lines.append("".join(out))
    return "\n".join(lines)


def _normalize_term(raw: str) -> str | None:
    cleaned = re.sub(r"\s+", " ", raw).strip(" .,:;!?()[]{}\"'")
    if len(cleaned) < 3 or len(cleaned) > 48:
        return None
    if cleaned.lower() in _STOPWORDS:
        return None
    # Skip pure numbers or formulas
    if not re.search(r"[A-Za-z]", cleaned):
        return None
    return cleaned


def _dedupe_terms(terms: list[str]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for t in terms:
        norm = _normalize_term(t)
        if norm and norm.lower() not in seen:
            seen.add(norm.lower())
            out.append(norm)
    return out


def classify_slide(
    index: int,
    title: str,
    raw_text: str,
    word_count: int,
    code_lines: int,
    equation_count: int,
    has_visual: bool,
) -> str:
    """Classify a slide into a pedagogical category."""
    low = f"{title} {raw_text}".lower()
    if index == 1 or "titlepage" in low or "maketitle" in low:
        return "title"
    if any(k in title.lower() for k in ("exercise", "quiz", "qcm", "your turn", "activity", "checkpoint", "practice")):
        return "exercise"
    if any(k in title.lower() for k in ("example", "worked", "walkthrough", "case study", "demo", "trace")):
        return "worked_example"
    if any(k in title.lower() for k in ("summary", "recap", "takeaway", "conclusion", "key points")):
        return "recap"
    if any(k in title.lower() for k in ("agenda", "outline", "roadmap", "contents", "part ", "section")):
        return "transition"
    if has_visual and word_count < 35 and code_lines == 0 and equation_count == 0:
        return "visual"
    if code_lines >= 4 or any(k in low for k in ("worked example", "for example", "suppose ", "let us compute")):
        return "worked_example"
    return "theory"


def _parse_beamer(raw_text: str) -> list[SlideContent]:
    cleaned = _strip_tex_comments(raw_text)
    slides: list[SlideContent] = []
    for idx, match in enumerate(_TEX_FRAME_BLOCK_RE.finditer(cleaned), start=1):
        brace_title = (match.group(1) or "").strip()
        body = match.group(2) or ""
        ft_m = _TEX_FRAMETITLE_RE.search(body)
        title = (ft_m.group(1).strip() if ft_m else brace_title) or f"Slide {idx}"

        notes_words = sum(len(n.split()) for n in _TEX_NOTE_RE.findall(body))
        body_no_notes = _TEX_NOTE_RE.sub(" ", body)

        code_lines = 0
        code_tokens = 0
        for cm in _TEX_CODE_ENV_RE.finditer(body_no_notes):
            code = cm.group(2).strip("\n")
            if code:
                code_lines += len(code.splitlines())
                code_tokens += len(_TOKEN_RE.findall(code))
        no_code = _TEX_CODE_ENV_RE.sub(" ", body_no_notes)

        display_eqs = len(_TEX_DISPLAY_MATH_RE.findall(no_code))
        no_disp_math = _TEX_DISPLAY_MATH_RE.sub(" ", no_code)
        inline_eqs = len(_TEX_INLINE_MATH_RE.findall(no_disp_math))
        no_math = _TEX_INLINE_MATH_RE.sub(" ", no_disp_math)

        bullet_count = len(_TEX_ITEM_RE.findall(no_math))
        has_visual = bool(_TEX_VISUAL_RE.search(no_math))

        terms = _TEX_TERM_RE.findall(no_math)
        for def_title in _TEX_DEF_ENV_RE.findall(no_math):
            if def_title:
                terms.append(def_title)
        candidate_terms = _dedupe_terms(terms)

        prose = _TEX_FRAMETITLE_RE.sub(" ", no_math)
        prose = _TEX_CMD_RE.sub(" ", prose)
        prose = re.sub(r"[{}]", " ", prose)
        prose = re.sub(r"\s+", " ", prose).strip()
        word_count = len(prose.split())

        stype = classify_slide(
            idx, title, body_no_notes, word_count, code_lines, display_eqs + inline_eqs, has_visual
        )
        slides.append(
            SlideContent(
                index=idx,
                title=title,
                raw_text=body_no_notes,
                prose_text=prose,
                equation_count=display_eqs + inline_eqs,
                display_equations=display_eqs,
                code_lines=code_lines,
                code_tokens=code_tokens,
                bullet_count=bullet_count,
                has_visual=has_visual,
                candidate_terms=candidate_terms,
                slide_type=stype,
                speaker_notes_words=notes_words,
            )
        )
    return slides


def _parse_markdown_slides(raw_text: str) -> list[SlideContent]:
    fm_m = _MD_FRONTMATTER_RE.match(raw_text)
    body = raw_text[fm_m.end() :] if fm_m else raw_text

    # Split on horizontal rule slide separators (Marp / Reveal.js style)
    if re.search(r"(?m)^---\s*$", body):
        chunks = [c.strip() for c in re.split(r"(?m)^---\s*$", body) if c.strip()]
    else:
        chunks = [c.strip() for c in re.split(r"(?m)(?=^# )", body) if c.strip()]

    slides: list[SlideContent] = []
    for idx, chunk in enumerate(chunks, start=1):
        hd_m = _MD_HEADING_RE.search(chunk)
        title = hd_m.group(1).strip() if hd_m else f"Slide {idx}"

        code_lines = 0
        code_tokens = 0
        has_visual = bool(_MD_VISUAL_RE.search(chunk))
        for cm in _MD_FENCED_CODE_RE.finditer(chunk):
            code = cm.group(1).strip("\n")
            if code:
                code_lines += len(code.splitlines())
                code_tokens += len(_TOKEN_RE.findall(code))
        no_code = _MD_FENCED_CODE_RE.sub(" ", chunk)
        for ic in _MD_INLINE_CODE_RE.findall(no_code):
            code_tokens += len(_TOKEN_RE.findall(ic))

        display_eqs = len(_MD_DISPLAY_MATH_RE.findall(no_code))
        no_disp_math = _MD_DISPLAY_MATH_RE.sub(" ", no_code)
        inline_eqs = len(_MD_INLINE_MATH_RE.findall(no_disp_math))
        no_math = _MD_INLINE_MATH_RE.sub(" ", no_disp_math)

        bullet_count = len(_MD_BULLET_RE.findall(no_math))
        candidate_terms = _dedupe_terms(_MD_TERM_RE.findall(no_math))

        prose = re.sub(r"[#*_`>|]", " ", no_math)
        prose = re.sub(r"\s+", " ", prose).strip()
        word_count = len(prose.split())

        stype = classify_slide(
            idx, title, chunk, word_count, code_lines, display_eqs + inline_eqs, has_visual
        )
        slides.append(
            SlideContent(
                index=idx,
                title=title,
                raw_text=chunk,
                prose_text=prose,
                equation_count=display_eqs + inline_eqs,
                display_equations=display_eqs,
                code_lines=code_lines,
                code_tokens=code_tokens,
                bullet_count=bullet_count,
                has_visual=has_visual,
                candidate_terms=candidate_terms,
                slide_type=stype,
            )
        )
    return slides


def _parse_pptx(path: Path) -> list[SlideContent]:
    try:
        from pptx import Presentation  # type: ignore[import-not-found]
    except ImportError as exc:
        raise RuntimeError(
            "Parsing .pptx files requires 'python-pptx'. Install with: pip install -e '.[pptx]'"
        ) from exc

    prs = Presentation(str(path))
    slides: list[SlideContent] = []
    for idx, slide in enumerate(prs.slides, start=1):
        title = ""
        texts: list[str] = []
        bullet_count = 0
        has_visual = False
        for shape in slide.shapes:
            if shape.shape_type in {13, 6}:  # PICTURE or GROUP
                has_visual = True
            if shape.has_text_frame:
                if not title and shape == slide.shapes.title:
                    title = shape.text_frame.text.strip()
                else:
                    for p in shape.text_frame.paragraphs:
                        t = p.text.strip()
                        if t:
                            texts.append(t)
                            if len(p.text.strip()) > 0 and p.level >= 0:
                                bullet_count += 1
        raw = "\n".join(texts)
        prose = re.sub(r"\s+", " ", raw).strip()
        word_count = len(prose.split())
        notes_words = 0
        if slide.has_notes_slide and slide.notes_slide.notes_text_frame:
            notes_words = len(slide.notes_slide.notes_text_frame.text.split())
        slide_title = title or f"Slide {idx}"
        stype = classify_slide(idx, slide_title, raw, word_count, 0, 0, has_visual)
        slides.append(
            SlideContent(
                index=idx,
                title=slide_title,
                raw_text=raw,
                prose_text=prose,
                bullet_count=bullet_count,
                has_visual=has_visual,
                slide_type=stype,
                speaker_notes_words=notes_words,
            )
        )
    return slides


def parse_deck(deck_path: str | Path) -> tuple[str, list[SlideContent]]:
    """Parse a presentation deck file and return (format, list[SlideContent])."""
    path = Path(deck_path).resolve()
    if not path.exists() or not path.is_file():
        raise FileNotFoundError(f"Deck file does not exist: {path}")

    suffix = path.suffix.lower()
    if suffix == ".tex":
        return "beamer", _parse_beamer(path.read_text(encoding="utf-8", errors="replace"))
    if suffix in {".md", ".markdown"}:
        return "markdown", _parse_markdown_slides(path.read_text(encoding="utf-8", errors="replace"))
    if suffix == ".pptx":
        return "pptx", _parse_pptx(path)
    raise ValueError(f"Unsupported deck format '{suffix}'. Supported: .tex, .md, .markdown, .pptx")
