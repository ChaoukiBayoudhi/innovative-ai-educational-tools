#!/usr/bin/env python3
"""Scaffold Phase 5 tools #25–#32 with zero-dep engines, tests, CLI, server stubs."""

from __future__ import annotations

import textwrap
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPOS = ROOT / "repos"

TOOLS = [
    {
        "num": 25,
        "slug": "accreditation-matrix-mcp",
        "pkg": "accreditation_matrix_mcp",
        "desc": "Map CLOs/assessments/artifacts to ABET/CTI/EUR-ACE/AACSB outcomes and compute evidence gaps.",
        "engine": '''from __future__ import annotations
from typing import Any

FRAMEWORKS: dict[str, list[str]] = {
    "ABET-EAC": ["SO1", "SO2", "SO3", "SO4", "SO5", "SO6", "SO7"],
    "EUR-ACE": ["KA1", "KA2", "KA3", "KA4", "KA5", "KA6", "KA7", "KA8"],
    "CTI": ["CTI1", "CTI2", "CTI3", "CTI4", "CTI5", "CTI6"],
    "AACSB": ["AACSB1", "AACSB2", "AACSB3", "AACSB4", "AACSB5"],
}


def list_frameworks() -> dict[str, Any]:
    return {"frameworks": {k: {"outcome_count": len(v), "outcomes": v} for k, v in FRAMEWORKS.items()}}


def build_clo_outcome_matrix(
    clos: list[dict[str, Any]],
    framework: str = "ABET-EAC",
) -> dict[str, Any]:
    """Build CLO→outcome coverage matrix and list unmapped outcomes/CLOs."""
    fw = framework.upper()
    if fw not in FRAMEWORKS:
        raise ValueError(f"Unknown framework {framework}. Choose from {sorted(FRAMEWORKS)}")
    outcomes = FRAMEWORKS[fw]
    matrix: dict[str, list[str]] = {o: [] for o in outcomes}
    unmapped_clos: list[str] = []
    for clo in clos:
        cid = str(clo.get("id", clo.get("clo_id", "")))
        mapped = [str(x) for x in clo.get("outcomes", clo.get("maps_to", []))]
        if not mapped:
            unmapped_clos.append(cid)
        for o in mapped:
            if o in matrix:
                matrix[o].append(cid)
    uncovered = [o for o, cids in matrix.items() if not cids]
    return {
        "framework": fw,
        "clo_count": len(clos),
        "matrix": matrix,
        "uncovered_outcomes": uncovered,
        "unmapped_clos": unmapped_clos,
        "coverage_ratio": round((len(outcomes) - len(uncovered)) / max(1, len(outcomes)), 3),
    }


def audit_evidence_gaps(
    matrix_result: dict[str, Any],
    assessments: list[dict[str, Any]],
    artifacts: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Require ≥1 assessment and ≥1 artifact evidence per covered outcome."""
    artifacts = artifacts or []
    gaps: list[dict[str, Any]] = []
    for outcome, clo_ids in matrix_result.get("matrix", {}).items():
        if not clo_ids:
            gaps.append({"outcome": outcome, "issue": "no_clo_mapping"})
            continue
        asses = [a for a in assessments if outcome in a.get("outcomes", []) or set(a.get("clos", [])) & set(clo_ids)]
        arts = [a for a in artifacts if outcome in a.get("outcomes", []) or set(a.get("clos", [])) & set(clo_ids)]
        if not asses:
            gaps.append({"outcome": outcome, "issue": "missing_assessment_evidence", "clos": clo_ids})
        if not arts:
            gaps.append({"outcome": outcome, "issue": "missing_artifact_evidence", "clos": clo_ids})
    return {
        "gap_count": len(gaps),
        "gaps": gaps,
        "ready_for_review": len(gaps) == 0,
    }
''',
        "tests": '''import unittest
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from accreditation_matrix_mcp.engine import list_frameworks, build_clo_outcome_matrix, audit_evidence_gaps

class TestAccreditation(unittest.TestCase):
    def test_list_frameworks(self):
        f = list_frameworks()
        self.assertIn("ABET-EAC", f["frameworks"])

    def test_coverage_and_unmapped(self):
        clos = [{"id": "CLO1", "outcomes": ["SO1", "SO2"]}, {"id": "CLO2", "outcomes": []}]
        m = build_clo_outcome_matrix(clos, "ABET-EAC")
        self.assertEqual(m["unmapped_clos"], ["CLO2"])
        self.assertIn("SO3", m["uncovered_outcomes"])
        self.assertGreater(m["coverage_ratio"], 0)

    def test_unknown_framework(self):
        with self.assertRaises(ValueError):
            build_clo_outcome_matrix([], "NOPE")

    def test_evidence_gaps(self):
        m = build_clo_outcome_matrix([{"id": "C1", "outcomes": ["SO1"]}], "ABET-EAC")
        g = audit_evidence_gaps(m, assessments=[], artifacts=[])
        self.assertTrue(g["gap_count"] >= 1)
        self.assertFalse(g["ready_for_review"])

    def test_ready_when_evidence_present(self):
        clos = [{"id": "C1", "outcomes": ["SO1"]}]
        m = build_clo_outcome_matrix(clos, "ABET-EAC")
        # only fill SO1; others still gap — just assert schema
        g = audit_evidence_gaps(
            {"matrix": {"SO1": ["C1"]}},
            assessments=[{"id": "A1", "outcomes": ["SO1"]}],
            artifacts=[{"id": "P1", "outcomes": ["SO1"]}],
        )
        self.assertEqual(g["gap_count"], 0)
        self.assertTrue(g["ready_for_review"])
''',
    },
    {
        "num": 26,
        "slug": "udl-accessibility-mcp",
        "pkg": "udl_accessibility_mcp",
        "desc": "Audit .tex/.md/.html course artifacts for UDL/WCAG-oriented structural accessibility issues.",
        "engine": '''from __future__ import annotations
import re
from pathlib import Path
from typing import Any

_IMG_MD = re.compile(r"!\\[([^\\]]*)\\]\\(([^)]+)\\)")
_IMG_HTML = re.compile(r"<img\\b([^>]*)>", re.I)
_ALT = re.compile(r'alt\\s*=\\s*("|\')(.*?)\\1', re.I)
_HEADING_MD = re.compile(r"^(#{1,6})\\s+", re.M)
_COLOR_HEX = re.compile(r"#[0-9a-fA-F]{3,8}")
_FONT_SIZE = re.compile(r"font-size\\s*:\\s*(\\d+)px", re.I)


def _scan_text(path: Path, text: str) -> list[dict[str, Any]]:
    findings: list[dict[str, Any]] = []
    for m in _IMG_MD.finditer(text):
        if not m.group(1).strip():
            findings.append({"file": path.name, "rule": "missing_alt_text", "detail": m.group(2), "severity": "high"})
    for m in _IMG_HTML.finditer(text):
        attrs = m.group(1)
        if not _ALT.search(attrs) or _ALT.search(attrs).group(2).strip() == "":
            findings.append({"file": path.name, "rule": "missing_alt_text", "detail": "html img", "severity": "high"})
    headings = _HEADING_MD.findall(text)
    levels = [len(h) for h in headings]
    for i in range(1, len(levels)):
        if levels[i] > levels[i - 1] + 1:
            findings.append({"file": path.name, "rule": "heading_skip", "detail": f"h{levels[i-1]} -> h{levels[i]}", "severity": "medium"})
    if path.suffix == ".tex" and "\\\\includegraphics" in text and "\\\\caption" not in text and "alt=" not in text.lower():
        findings.append({"file": path.name, "rule": "tex_figure_without_caption", "detail": "includegraphics", "severity": "medium"})
    for m in _FONT_SIZE.finditer(text):
        if int(m.group(1)) < 12:
            findings.append({"file": path.name, "rule": "font_size_below_12px", "detail": m.group(0), "severity": "low"})
    # crude contrast heuristic: light gray on white-ish backgrounds in inline CSS
    if re.search(r"color\\s*:\\s*#(ccc|ddd|eee|fff)", text, re.I):
        findings.append({"file": path.name, "rule": "low_contrast_color_suspect", "detail": "light gray/white text", "severity": "high"})
    if "$$" in text or "\\\\begin{equation}" in text:
        # reading order hint for math-heavy files
        if not re.search(r"(math|equation).*aria|alttext|\\\\alt", text, re.I):
            findings.append({"file": path.name, "rule": "math_alt_missing", "detail": "equations without alt/aria hint", "severity": "medium"})
    return findings


def audit_accessibility(course_dir: str, min_font_px: int = 12) -> dict[str, Any]:
    root = Path(course_dir)
    if not root.exists():
        raise ValueError(f"course_dir not found: {course_dir}")
    findings: list[dict[str, Any]] = []
    files = 0
    for path in sorted(root.rglob("*")):
        if path.suffix.lower() not in {".md", ".tex", ".html", ".htm"}:
            continue
        files += 1
        findings.extend(_scan_text(path, path.read_text(encoding="utf-8", errors="ignore")))
    high = sum(1 for f in findings if f["severity"] == "high")
    return {
        "files_scanned": files,
        "finding_count": len(findings),
        "high_severity": high,
        "udl_pass": high == 0,
        "findings": findings,
        "min_font_px": min_font_px,
    }
''',
        "tests": '''import tempfile, unittest
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from udl_accessibility_mcp.engine import audit_accessibility

class TestUdl(unittest.TestCase):
    def test_missing_alt(self):
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "a.md").write_text("![ ](x.png)\\n", encoding="utf-8")
            r = audit_accessibility(tmp)
            self.assertFalse(r["udl_pass"])
            self.assertTrue(any(f["rule"] == "missing_alt_text" for f in r["findings"]))

    def test_clean_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "a.md").write_text("# Title\\n\\n![cat](c.png)\\n", encoding="utf-8")
            r = audit_accessibility(tmp)
            self.assertEqual(r["files_scanned"], 1)
            self.assertTrue(r["udl_pass"] or r["high_severity"] == 0)

    def test_empty_dir(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = audit_accessibility(tmp)
            self.assertEqual(r["files_scanned"], 0)
            self.assertTrue(r["udl_pass"])

    def test_heading_skip(self):
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "a.md").write_text("# H1\\n#### H4\\n", encoding="utf-8")
            r = audit_accessibility(tmp)
            self.assertTrue(any(f["rule"] == "heading_skip" for f in r["findings"]))

    def test_missing_dir_raises(self):
        with self.assertRaises(ValueError):
            audit_accessibility("/no/such/dir/xyz")
''',
    },
    {
        "num": 27,
        "slug": "peer-review-calib-mcp",
        "pkg": "peer_review_calib_mcp",
        "desc": "Calibrate double-blind peer reviews: outlier detection, consensus weights, collusion rings.",
        "engine": '''from __future__ import annotations
from collections import defaultdict
from statistics import mean, pstdev
from typing import Any


def calibrate_peer_reviews(reviews: list[dict[str, Any]], z_threshold: float = 2.0) -> dict[str, Any]:
    """reviews: [{reviewer_id, submission_id, score}] scores on a shared scale."""
    if not reviews:
        raise ValueError("reviews must be non-empty")
    by_sub: dict[str, list[float]] = defaultdict(list)
    by_rev: dict[str, list[float]] = defaultdict(list)
    for r in reviews:
        s = float(r["score"])
        by_sub[str(r["submission_id"])].append(s)
        by_rev[str(r["reviewer_id"])].append(s)

    sub_mean = {k: mean(v) for k, v in by_sub.items()}
    outliers: list[dict[str, Any]] = []
    for r in reviews:
        sid = str(r["submission_id"])
        scores = by_sub[sid]
        if len(scores) < 2:
            continue
        mu, sd = mean(scores), pstdev(scores)
        if sd < 1e-9:
            continue
        z = (float(r["score"]) - mu) / sd
        if abs(z) >= z_threshold:
            outliers.append({"reviewer_id": r["reviewer_id"], "submission_id": sid, "z": round(z, 3)})

    # reviewer weight = inverse mean absolute deviation from submission means
    weights: dict[str, float] = {}
    for rid, scores in by_rev.items():
        # find reviews by this reviewer
        errs = []
        for r in reviews:
            if str(r["reviewer_id"]) != rid:
                continue
            errs.append(abs(float(r["score"]) - sub_mean[str(r["submission_id"])]))
        mad = mean(errs) if errs else 0.0
        weights[rid] = round(1.0 / (1.0 + mad), 3)

    return {
        "n_reviews": len(reviews),
        "n_reviewers": len(by_rev),
        "n_submissions": len(by_sub),
        "outliers": outliers,
        "reviewer_weights": weights,
    }


def detect_collusion_rings(reviews: list[dict[str, Any]], min_reciprocal: int = 2) -> dict[str, Any]:
    """Flag reviewer pairs with reciprocal high scores (possible collusion)."""
    # map reviewer->submission author if provided; else use submission_id as author proxy
    pair_scores: dict[tuple[str, str], list[float]] = defaultdict(list)
    for r in reviews:
        a = str(r["reviewer_id"])
        b = str(r.get("author_id", r["submission_id"]))
        if a == b:
            continue
        pair_scores[(a, b)].append(float(r["score"]))
    rings: list[dict[str, Any]] = []
    seen: set[tuple[str, str]] = set()
    for (a, b), scores_ab in pair_scores.items():
        scores_ba = pair_scores.get((b, a), [])
        if len(scores_ab) >= 1 and len(scores_ba) >= 1:
            key = tuple(sorted((a, b)))
            if key in seen:
                continue
            seen.add(key)
            avg = (mean(scores_ab) + mean(scores_ba)) / 2
            if avg >= 4.0 and (len(scores_ab) + len(scores_ba)) >= min_reciprocal:
                rings.append({"reviewers": [a, b], "mean_reciprocal_score": round(avg, 3), "exchanges": len(scores_ab) + len(scores_ba)})
    return {"ring_count": len(rings), "rings": rings}
''',
        "tests": '''import unittest
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from peer_review_calib_mcp.engine import calibrate_peer_reviews, detect_collusion_rings

class TestPeer(unittest.TestCase):
    def test_empty_raises(self):
        with self.assertRaises(ValueError):
            calibrate_peer_reviews([])

    def test_outlier(self):
        reviews = [
            {"reviewer_id": "r1", "submission_id": "s1", "score": 5},
            {"reviewer_id": "r2", "submission_id": "s1", "score": 5},
            {"reviewer_id": "r3", "submission_id": "s1", "score": 1},
        ]
        res = calibrate_peer_reviews(reviews, z_threshold=1.0)
        self.assertTrue(any(o["reviewer_id"] == "r3" for o in res["outliers"]))
        self.assertIn("r1", res["reviewer_weights"])

    def test_weights_prefer_consensus(self):
        reviews = [
            {"reviewer_id": "good", "submission_id": "s1", "score": 4},
            {"reviewer_id": "bad", "submission_id": "s1", "score": 1},
            {"reviewer_id": "good", "submission_id": "s2", "score": 3},
            {"reviewer_id": "bad", "submission_id": "s2", "score": 5},
        ]
        res = calibrate_peer_reviews(reviews)
        self.assertGreaterEqual(res["reviewer_weights"]["good"], res["reviewer_weights"]["bad"])

    def test_collusion_ring(self):
        reviews = [
            {"reviewer_id": "A", "submission_id": "B", "author_id": "B", "score": 5},
            {"reviewer_id": "B", "submission_id": "A", "author_id": "A", "score": 5},
        ]
        rings = detect_collusion_rings(reviews, min_reciprocal=2)
        self.assertEqual(rings["ring_count"], 1)

    def test_no_ring(self):
        reviews = [
            {"reviewer_id": "A", "submission_id": "X", "author_id": "X", "score": 3},
            {"reviewer_id": "B", "submission_id": "Y", "author_id": "Y", "score": 3},
        ]
        self.assertEqual(detect_collusion_rings(reviews)["ring_count"], 0)
''',
    },
    {
        "num": 28,
        "slug": "plagiarism-style-mcp",
        "pkg": "plagiarism_style_mcp",
        "desc": "Privacy-first draft-evolution stylometry across snapshots (explainable signals, not AI accusations).",
        "engine": '''from __future__ import annotations
import math
import re
from collections import Counter
from typing import Any

_WORD = re.compile(r"[A-Za-zÀ-ÿ']+")


def _features(text: str) -> dict[str, float]:
    words = [w.lower() for w in _WORD.findall(text)]
    chars = len(text)
    n = max(1, len(words))
    avg_len = sum(len(w) for w in words) / n
    uniq = len(set(words)) / n
    punct = sum(1 for c in text if c in ",.;:!?") / max(1, chars)
    function_words = {"the", "a", "an", "and", "or", "but", "if", "to", "of", "in", "on", "for", "le", "la", "les", "de", "des", "et", "ou"}
    fw = sum(1 for w in words if w in function_words) / n
    return {
        "avg_word_len": round(avg_len, 4),
        "type_token_ratio": round(uniq, 4),
        "punct_density": round(punct, 4),
        "function_word_ratio": round(fw, 4),
        "word_count": float(n),
    }


def _dist(a: dict[str, float], b: dict[str, float]) -> float:
    keys = ["avg_word_len", "type_token_ratio", "punct_density", "function_word_ratio"]
    return round(math.sqrt(sum((a[k] - b[k]) ** 2 for k in keys)), 4)


def compare_draft_snapshots(snapshots: list[dict[str, Any]], shift_threshold: float = 0.35) -> dict[str, Any]:
    """snapshots: [{id, text}] in chronological order. Returns explainable style shifts."""
    if len(snapshots) < 2:
        raise ValueError("Need at least 2 draft snapshots")
    feats = []
    for s in snapshots:
        f = _features(str(s.get("text", "")))
        f["id"] = str(s.get("id", ""))
        feats.append(f)
    shifts = []
    for i in range(1, len(feats)):
        d = _dist(feats[i - 1], feats[i])
        shifts.append({
            "from": feats[i - 1]["id"],
            "to": feats[i]["id"],
            "style_distance": d,
            "flagged": d >= shift_threshold,
            "signals": {
                k: {"before": feats[i - 1][k], "after": feats[i][k]}
                for k in ["avg_word_len", "type_token_ratio", "punct_density", "function_word_ratio"]
            },
        })
    return {
        "snapshot_count": len(snapshots),
        "shift_threshold": shift_threshold,
        "features": feats,
        "shifts": shifts,
        "any_flagged": any(s["flagged"] for s in shifts),
        "disclaimer": "Explainable stylometric signals only — not proof of misconduct or AI authorship.",
    }


def pairwise_overlap(text_a: str, text_b: str, n: int = 5) -> dict[str, Any]:
    """Character n-gram Jaccard overlap (local corpus only)."""
    def grams(t: str) -> Counter:
        t = re.sub(r"\\s+", " ", t.lower())
        return Counter(t[i : i + n] for i in range(max(0, len(t) - n + 1)))
    ga, gb = grams(text_a), grams(text_b)
    inter = sum((ga & gb).values())
    union = sum((ga | gb).values()) or 1
    return {"n": n, "jaccard": round(inter / union, 4), "shared_ngrams": inter}
''',
        "tests": '''import unittest
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from plagiarism_style_mcp.engine import compare_draft_snapshots, pairwise_overlap

class TestStyle(unittest.TestCase):
    def test_need_two_snapshots(self):
        with self.assertRaises(ValueError):
            compare_draft_snapshots([{"id": "1", "text": "hi"}])

    def test_stable_style(self):
        t = "The quick brown fox jumps over the lazy dog and the cat."
        res = compare_draft_snapshots([
            {"id": "v1", "text": t},
            {"id": "v2", "text": t + " The fox was quick."},
        ], shift_threshold=0.35)
        self.assertFalse(res["any_flagged"])
        self.assertIn("disclaimer", res)

    def test_shift_flagged(self):
        res = compare_draft_snapshots([
            {"id": "v1", "text": "I think the method is ok because we tried it."},
            {"id": "v2", "text": "Moreover, furthermore, the methodological paradigm necessitates comprehensive interrogation of latent constructs; consequently, empirical triangulation was effectuated."},
        ], shift_threshold=0.1)
        self.assertTrue(res["any_flagged"])

    def test_overlap_identical(self):
        o = pairwise_overlap("abcdefghi", "abcdefghi", n=3)
        self.assertEqual(o["jaccard"], 1.0)

    def test_overlap_disjoint(self):
        o = pairwise_overlap("aaaaaaa", "bbbbbbb", n=3)
        self.assertEqual(o["jaccard"], 0.0)
''',
    },
    {
        "num": 29,
        "slug": "syllabus-contract-mcp",
        "pkg": "syllabus_contract_mcp",
        "desc": "Parse syllabus Markdown into a machine-checkable contract: weights, policies, calendar dates.",
        "engine": '''from __future__ import annotations
import re
from typing import Any

_WEIGHT = re.compile(r"(?P<label>[A-Za-z][A-Za-z0-9 \\-/]{0,40}?)\\s*[:=\\-]\\s*(?P<pct>\\d{1,3})\\s*%")
_DATE = re.compile(r"\\b(\\d{4}-\\d{2}-\\d{2}|\\d{1,2}/\\d{1,2}/\\d{2,4})\\b")
_AI_POLICY = re.compile(r"\\b(AI|ChatGPT|LLM|generative)\\b", re.I)
_MAKEUP = re.compile(r"\\b(make[- ]?up|rattrapage|absence justifi)", re.I)


def parse_syllabus_contract(text: str) -> dict[str, Any]:
    weights = []
    for m in _WEIGHT.finditer(text):
        weights.append({"component": m.group("label").strip(), "percent": int(m.group("pct"))})
    # dedupe identical
    seen = set()
    uniq = []
    for w in weights:
        key = (w["component"].lower(), w["percent"])
        if key in seen:
            continue
        seen.add(key)
        uniq.append(w)
    total = sum(w["percent"] for w in uniq)
    dates = list(dict.fromkeys(_DATE.findall(text)))
    return {
        "grading_components": uniq,
        "weight_sum": total,
        "weights_sum_to_100": total == 100,
        "dates_found": dates,
        "ai_use_policy_mentioned": bool(_AI_POLICY.search(text)),
        "makeup_policy_mentioned": bool(_MAKEUP.search(text)),
    }


def verify_against_calendar(contract: dict[str, Any], calendar_dates: list[str]) -> dict[str, Any]:
    cal = set(calendar_dates)
    found = set(contract.get("dates_found", []))
    missing = sorted(found - cal)
    extra_ok = sorted(found & cal)
    return {
        "dates_in_syllabus": sorted(found),
        "matched_official": extra_ok,
        "not_on_official_calendar": missing,
        "calendar_aligned": len(missing) == 0,
    }


def audit_syllabus_contract(text: str, calendar_dates: list[str] | None = None) -> dict[str, Any]:
    contract = parse_syllabus_contract(text)
    issues = []
    if not contract["weights_sum_to_100"]:
        issues.append(f"grading_weights_sum_{contract['weight_sum']}_not_100")
    if not contract["ai_use_policy_mentioned"]:
        issues.append("missing_ai_use_policy")
    if not contract["makeup_policy_mentioned"]:
        issues.append("missing_makeup_policy")
    cal = None
    if calendar_dates is not None:
        cal = verify_against_calendar(contract, calendar_dates)
        if not cal["calendar_aligned"]:
            issues.append("date_mismatch_vs_official_calendar")
    return {"contract": contract, "calendar_check": cal, "issues": issues, "contract_ok": len(issues) == 0}
''',
        "tests": '''import unittest
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from syllabus_contract_mcp.engine import parse_syllabus_contract, audit_syllabus_contract, verify_against_calendar

class TestSyllabus(unittest.TestCase):
    def test_weights_100(self):
        text = "Exam: 40%\\nProject: 40%\\nLabs: 20%\\nAI policy: ChatGPT allowed with citation.\\nMakeup exam available.\\nMidterm 2026-03-15"
        c = parse_syllabus_contract(text)
        self.assertTrue(c["weights_sum_to_100"])
        self.assertTrue(c["ai_use_policy_mentioned"])

    def test_weights_not_100(self):
        c = parse_syllabus_contract("Exam: 50%\\nProject: 40%")
        self.assertFalse(c["weights_sum_to_100"])

    def test_calendar_mismatch(self):
        text = "Exam: 100%\\nDate 2026-03-15\\nAI tools forbidden.\\nMakeup: none."
        r = audit_syllabus_contract(text, calendar_dates=["2026-03-20"])
        self.assertIn("date_mismatch_vs_official_calendar", r["issues"])

    def test_ok_contract(self):
        text = "Exam: 100%\\nAI use: LLM banned.\\nMakeup policy: medical only.\\nFinal 2026-06-01"
        r = audit_syllabus_contract(text, calendar_dates=["2026-06-01"])
        self.assertTrue(r["contract_ok"])

    def test_verify_calendar_helper(self):
        v = verify_against_calendar({"dates_found": ["2026-01-01"]}, ["2026-01-01"])
        self.assertTrue(v["calendar_aligned"])
''',
    },
    {
        "num": 30,
        "slug": "lab-env-preflight-mcp",
        "pkg": "lab_env_preflight_mcp",
        "desc": "Deterministic lab environment verifier against env-contract.yaml before class.",
        "engine": '''from __future__ import annotations
import json
import os
import shutil
import socket
import sys
from pathlib import Path
from typing import Any


def _parse_simple_yaml(text: str) -> dict[str, Any]:
    """Minimal YAML subset: key: value, lists with - items. No third-party PyYAML."""
    data: dict[str, Any] = {}
    current_list: str | None = None
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].rstrip()
        if not line.strip():
            continue
        if line.lstrip().startswith("- ") and current_list:
            data.setdefault(current_list, [])
            if not isinstance(data[current_list], list):
                data[current_list] = []
            data[current_list].append(line.lstrip()[2:].strip().strip(chr(34)+chr(39)))
            continue
        if ":" in line and not line.strip().startswith("-"):
            key, val = line.split(":", 1)
            key = key.strip()
            val = val.strip().strip(chr(34)+chr(39))
            if val == "" or val == "|" or val == ">":
                current_list = key
                data[key] = []
            else:
                current_list = None
                if val.lower() in {"true", "false"}:
                    data[key] = val.lower() == "true"
                else:
                    try:
                        data[key] = int(val)
                    except ValueError:
                        try:
                            data[key] = float(val)
                        except ValueError:
                            data[key] = val
    return data


def load_env_contract(path: str) -> dict[str, Any]:
    p = Path(path)
    text = p.read_text(encoding="utf-8")
    if p.suffix.lower() == ".json":
        return json.loads(text)
    return _parse_simple_yaml(text)


def _port_open(port: int, host: str = "127.0.0.1") -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.3)
        return s.connect_ex((host, port)) == 0


def preflight_lab_env(contract: dict[str, Any] | None = None, contract_path: str | None = None) -> dict[str, Any]:
    if contract is None:
        if not contract_path:
            raise ValueError("Provide contract or contract_path")
        contract = load_env_contract(contract_path)
    checks: list[dict[str, Any]] = []
    ok = True

    min_py = str(contract.get("python", contract.get("python_version", "")))
    if min_py:
        cur = f"{sys.version_info.major}.{sys.version_info.minor}"
        passed = tuple(map(int, cur.split(".")[:2])) >= tuple(map(int, min_py.split(".")[:2]))
        ok &= passed
        checks.append({"check": "python_version", "required": min_py, "found": cur, "passed": passed})

    for exe in contract.get("commands", contract.get("require_commands", [])) or []:
        path = shutil.which(str(exe))
        passed = path is not None
        ok &= passed
        checks.append({"check": "command", "required": exe, "found": path, "passed": passed})

    for port in contract.get("ports_free", []) or []:
        busy = _port_open(int(port))
        passed = not busy
        ok &= passed
        checks.append({"check": "port_free", "required": int(port), "found": "busy" if busy else "free", "passed": passed})

    for port in contract.get("ports_listening", []) or []:
        up = _port_open(int(port))
        ok &= up
        checks.append({"check": "port_listening", "required": int(port), "found": "up" if up else "down", "passed": up})

    for envk in contract.get("env_vars", []) or []:
        passed = envk in os.environ and bool(os.environ.get(envk))
        ok &= passed
        checks.append({"check": "env_var", "required": envk, "found": "set" if passed else "missing", "passed": passed})

    return {"ready": ok, "check_count": len(checks), "failed": [c for c in checks if not c["passed"]], "checks": checks}
''',
        "tests": '''import os, tempfile, unittest
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from lab_env_preflight_mcp.engine import preflight_lab_env, load_env_contract

class TestPreflight(unittest.TestCase):
    def test_python_version_pass(self):
        r = preflight_lab_env({"python": "3.8", "commands": ["python3"]})
        self.assertTrue(any(c["check"] == "python_version" and c["passed"] for c in r["checks"]))

    def test_missing_command(self):
        r = preflight_lab_env({"commands": ["definitely_missing_bin_xyz_123"]})
        self.assertFalse(r["ready"])

    def test_load_yaml_contract(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "env-contract.yaml"
            p.write_text("python: \\"3.8\\"\\ncommands:\\n  - python3\\n", encoding="utf-8")
            c = load_env_contract(str(p))
            self.assertEqual(c["python"], "3.8")
            r = preflight_lab_env(contract_path=str(p))
            self.assertIn("ready", r)

    def test_port_free_high(self):
        r = preflight_lab_env({"ports_free": [59999]})
        self.assertTrue(all(c["passed"] for c in r["checks"] if c["check"] == "port_free"))

    def test_requires_contract(self):
        with self.assertRaises(ValueError):
            preflight_lab_env()
''',
    },
    {
        "num": 31,
        "slug": "feedback-quality-mcp",
        "pkg": "feedback_quality_mcp",
        "desc": "Audit written feedback against Nicol & Macfarlane-Dick principles (actionable, criterion-tied, specific).",
        "engine": '''from __future__ import annotations
import re
from typing import Any

_NEXT = re.compile(r"\\b(next|try|consider|revise|improve|ajoutez|essayez|prochaine)\\b", re.I)
_GENERIC = re.compile(r"\\b(good job|well done|nice work|great|bravo|continue like this|bon travail)\\b", re.I)
_GROWTH = re.compile(r"\\b(yet|progress|improve|develop|strengthen|progresser|améliorer)\\b", re.I)


def audit_feedback(
    comments: list[dict[str, Any]],
    rubric_criteria: list[str] | None = None,
) -> dict[str, Any]:
    """comments: [{id, text, criterion?}]"""
    if not comments:
        raise ValueError("comments must be non-empty")
    rubric_criteria = [c.lower() for c in (rubric_criteria or [])]
    out = []
    for c in comments:
        text = str(c.get("text", ""))
        flags = []
        if not _NEXT.search(text):
            flags.append("missing_actionable_next_step")
        if _GENERIC.search(text) and len(text.split()) < 12:
            flags.append("generic_praise_only")
        if not _GROWTH.search(text):
            flags.append("missing_growth_oriented_phrasing")
        crit = str(c.get("criterion", "")).lower()
        tied = False
        if crit and rubric_criteria:
            tied = crit in rubric_criteria
        elif rubric_criteria:
            tied = any(rc in text.lower() for rc in rubric_criteria)
        else:
            tied = bool(crit)
        if rubric_criteria and not tied:
            flags.append("not_tied_to_rubric_criterion")
        # specificity: presence of numbers/quotes/code identifiers
        specific = bool(re.search(r"(\\d+|`[^`]+`|\\"[^\"]{3,}\\")", text))
        if not specific:
            flags.append("low_specificity")
        out.append({
            "id": c.get("id"),
            "flag_count": len(flags),
            "flags": flags,
            "quality_pass": len(flags) == 0,
        })
    passed = sum(1 for x in out if x["quality_pass"])
    return {
        "n_comments": len(out),
        "passed": passed,
        "pass_rate": round(passed / len(out), 3),
        "comments": out,
    }
''',
        "tests": '''import unittest
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from feedback_quality_mcp.engine import audit_feedback

class TestFeedback(unittest.TestCase):
    def test_empty_raises(self):
        with self.assertRaises(ValueError):
            audit_feedback([])

    def test_good_comment(self):
        r = audit_feedback([
            {"id": "1", "criterion": "clarity", "text": "Clarity: improve paragraph 2; try adding 1 example of edge case yet."},
        ], rubric_criteria=["clarity"])
        self.assertEqual(r["passed"], 1)

    def test_generic_fail(self):
        r = audit_feedback([{"id": "1", "text": "Good job!"}], rubric_criteria=["clarity"])
        self.assertEqual(r["passed"], 0)
        self.assertIn("generic_praise_only", r["comments"][0]["flags"])

    def test_french_next_step(self):
        r = audit_feedback([
            {"id": "1", "criterion": "style", "text": "Style: essayez d'améliorer la phrase 3 avec 2 exemples concrets."},
        ], rubric_criteria=["style"])
        self.assertTrue(r["comments"][0]["quality_pass"] or "missing_actionable_next_step" not in r["comments"][0]["flags"])

    def test_untied_criterion(self):
        r = audit_feedback([
            {"id": "1", "text": "Please revise section 4 to improve structure yet."},
        ], rubric_criteria=["clarity"])
        self.assertIn("not_tied_to_rubric_criterion", r["comments"][0]["flags"])
''',
    },
    {
        "num": 32,
        "slug": "concept-transfer-mcp",
        "pkg": "concept_transfer_mcp",
        "desc": "Generate & verify far-transfer prompts applying Domain A principles to unfamiliar Domain B.",
        "engine": '''from __future__ import annotations
from typing import Any

_TEMPLATES = [
    "Map the core principle of {principle} from {domain_a} onto {domain_b}. What is the analogue of {entity_a}?",
    "In {domain_a}, {principle} optimizes {entity_a}. Design the corresponding procedure in {domain_b} and state one failure mode.",
    "Give a counterexample in {domain_b} showing where a naive transfer of {principle} from {domain_a} breaks.",
    "Identify invariants preserved when transferring {principle} from {domain_a} to {domain_b}.",
]


def generate_transfer_prompts(
    principle: str,
    domain_a: str,
    domain_b: str,
    entity_a: str = "the key structure",
    count: int = 4,
) -> dict[str, Any]:
    if not principle or not domain_a or not domain_b:
        raise ValueError("principle, domain_a, and domain_b are required")
    if domain_a.strip().lower() == domain_b.strip().lower():
        raise ValueError("domain_a and domain_b must differ for far transfer")
    prompts = []
    for i, tpl in enumerate(_TEMPLATES[: max(1, min(count, len(_TEMPLATES)))], start=1):
        prompts.append({
            "id": f"T{i}",
            "prompt": tpl.format(principle=principle, domain_a=domain_a, domain_b=domain_b, entity_a=entity_a),
            "requires_far_transfer": True,
        })
    return {
        "principle": principle,
        "domain_a": domain_a,
        "domain_b": domain_b,
        "prompt_count": len(prompts),
        "prompts": prompts,
    }


def verify_transfer_answer(
    answer: str,
    domain_a: str,
    domain_b: str,
    principle: str,
    min_chars: int = 40,
) -> dict[str, Any]:
    """Heuristic verification: answer must reference both domains + principle and not stay in domain_a only."""
    text = (answer or "").lower()
    issues = []
    if len(answer or "") < min_chars:
        issues.append("too_short")
    if domain_a.lower() not in text:
        issues.append("missing_domain_a_reference")
    if domain_b.lower() not in text:
        issues.append("missing_domain_b_reference")
    if principle.lower() not in text:
        issues.append("missing_principle_reference")
    # shallow if only lists domain_a jargon without domain_b application verbs
    apply_verbs = ["analog", "map", "transfer", "correspond", "équivalent", "analogue", "appliquer"]
    if not any(v in text for v in apply_verbs):
        issues.append("missing_transfer_language")
    return {
        "pass": len(issues) == 0,
        "issues": issues,
        "score": round(max(0.0, 1.0 - 0.25 * len(issues)), 2),
    }
''',
        "tests": '''import unittest
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from concept_transfer_mcp.engine import generate_transfer_prompts, verify_transfer_answer

class TestTransfer(unittest.TestCase):
    def test_generate(self):
        r = generate_transfer_prompts("graph search", "AI", "supply-chain recovery", entity_a="frontier")
        self.assertEqual(r["prompt_count"], 4)
        self.assertIn("supply-chain", r["prompts"][0]["prompt"])

    def test_same_domain_raises(self):
        with self.assertRaises(ValueError):
            generate_transfer_prompts("x", "AI", "ai")

    def test_verify_pass(self):
        ans = "Graph search in AI maps to supply-chain recovery: the frontier corresponds to candidate reroutes; transfer the expansion order."
        v = verify_transfer_answer(ans, "AI", "supply-chain recovery", "graph search")
        self.assertTrue(v["pass"])

    def test_verify_fail_short(self):
        v = verify_transfer_answer("nope", "AI", "Ops", "search")
        self.assertFalse(v["pass"])
        self.assertIn("too_short", v["issues"])

    def test_count_clamp(self):
        r = generate_transfer_prompts("p", "A", "B", count=1)
        self.assertEqual(r["prompt_count"], 1)
''',
    },
]


CLI_TEMPLATE = '''from __future__ import annotations
import argparse
import json
import sys
from typing import Any

from . import engine


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="{desc}")
    parser.add_argument("command", help="engine function name")
    parser.add_argument("--json", dest="json_arg", default="{{}}", help="JSON object of kwargs")
    parser.add_argument("--file", dest="json_file", help="path to JSON kwargs")
    args = parser.parse_args(argv)
    fn = getattr(engine, args.command, None)
    if fn is None or args.command.startswith("_"):
        print(json.dumps({{"error": "unknown_command", "command": args.command}}), file=sys.stderr)
        return 2
    payload: dict[str, Any]
    if args.json_file:
        payload = json.loads(open(args.json_file, encoding="utf-8").read())
    else:
        payload = json.loads(args.json_arg)
    result = fn(**payload)
    print(json.dumps(result, indent=2, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
'''

SERVER_TEMPLATE = '''"""MCP server for {slug} (stdio + optional Streamable HTTP)."""
from __future__ import annotations
import json, sys
from typing import Any
from . import engine

def _create_fastmcp_server() -> Any:
    try:
        from mcp.server.fastmcp import FastMCP  # type: ignore[import-not-found]
    except ImportError as exc:
        raise RuntimeError("Install mcp with: pip install -e '.[mcp]'") from exc
    mcp = FastMCP("{slug}")
{tools}
    return mcp

def main(argv: list[str] | None = None) -> int:
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--transport", choices=("stdio", "http"), default="stdio")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--host", default="127.0.0.1")
    args = parser.parse_args(argv)
    try:
        server = _create_fastmcp_server()
    except RuntimeError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    if args.transport == "stdio":
        server.run()
        return 0
    try:
        server.run(transport="streamable-http", host=args.host, port=args.port)
        return 0
    except TypeError:
        try:
            server.run(transport="sse", host=args.host, port=args.port)
            return 0
        except TypeError:
            print("HTTP transport unsupported; use integrations/chatgpt/http_bridge.py", file=sys.stderr)
            return 2

if __name__ == "__main__":
    raise SystemExit(main())
'''


def public_fns(engine_src: str) -> list[str]:
    import ast
    tree = ast.parse(engine_src)
    return [n.name for n in tree.body if isinstance(n, ast.FunctionDef) and not n.name.startswith("_")]


def build_one(t: dict) -> Path:
    num = t["num"]
    slug = t["slug"]
    pkg = t["pkg"]
    dirname = f"{num:02d}-{slug}"
    root = REPOS / dirname
    src = root / "src" / pkg
    src.mkdir(parents=True, exist_ok=True)
    (root / "tests").mkdir(exist_ok=True)
    (root / "skill").mkdir(exist_ok=True)
    (root / "examples").mkdir(exist_ok=True)
    (src / "__init__.py").write_text('__version__ = "0.1.0"\n__all__ = ["engine"]\n')
    (src / "engine.py").write_text(t["engine"] if t["engine"].endswith("\\n") else t["engine"] + "\\n")
    (src / "cli.py").write_text(CLI_TEMPLATE.format(desc=t["desc"]))
    fns = public_fns(t["engine"])
    tool_blocks = []
    for fn in fns:
        tool_blocks.append(
            f'''
    @mcp.tool()
    def tool_{fn}(payload: dict[str, Any] | None = None) -> str:
        """Call engine.{fn} with a JSON object of keyword arguments."""
        result = engine.{fn}(**(payload or {{}}))
        return result if isinstance(result, str) else json.dumps(result, indent=2, default=str)
'''
        )
    (src / "server.py").write_text(SERVER_TEMPLATE.format(slug=slug, tools="".join(tool_blocks)))
    (root / "tests" / "test_engine.py").write_text(t["tests"] if t["tests"].endswith("\\n") else t["tests"] + "\\n")
    (root / "pyproject.toml").write_text(
        textwrap.dedent(
            f'''\
            [build-system]
            requires = ["setuptools>=68.0"]
            build-backend = "setuptools.build_meta"

            [project]
            name = "{slug}"
            version = "0.1.0"
            description = "{t["desc"]}"
            requires-python = ">=3.10"
            dependencies = []

            [project.optional-dependencies]
            mcp = ["mcp>=1.2.0"]

            [project.scripts]
            {slug} = "{pkg}.server:main"
            {slug.replace("-mcp", "")}-cli = "{pkg}.cli:main"
            {slug}-cli = "{pkg}.cli:main"

            [tool.setuptools.packages.find]
            where = ["src"]
            '''
        )
    )
    (root / "skill" / "SKILL.md").write_text(
        f"# {slug}\n\n{t['desc']}\n\nCall the deterministic engine/CLI; never invent coverage ratios, stylometry distances, or schedule feasibility.\n"
    )
    (root / "examples" / "sample_input.json").write_text('{"note": "see tests for fixtures"}\n')
    (root / "README.md").write_text(f"# {slug}\\n\\n{t['desc']}\\n")
    print("built", dirname)
    return root


def main() -> None:
    for t in TOOLS:
        build_one(t)


if __name__ == "__main__":
    main()
