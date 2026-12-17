"""Core controlled fault-injection and surgical test-isolation verifier."""

from __future__ import annotations

import difflib
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

from .models import FaultLabReport, FaultSpec, FaultVerificationResult

FAULT_CATALOG: list[dict[str, str]] = [
    {
        "category": "off_by_one",
        "description": "Shifts a boundary comparison (<= vs <, >= vs >) or loop bound (range(n) vs range(n-1)).",
        "typical_course": "Algorithms, Data Structures, Python/Java Foundations",
    },
    {
        "category": "sql_injection",
        "description": "Replaces parameterized SQL execution with unsafe string interpolation.",
        "typical_course": "Secure Coding, Django/Spring Boot, Databases",
    },
    {
        "category": "n_plus_one",
        "description": "Replaces batched/prefetched lookup with per-item query execution.",
        "typical_course": "ORM Performance, Backend Engineering",
    },
    {
        "category": "race_condition",
        "description": "Removes lock guard or widens check-then-act window on shared state.",
        "typical_course": "Concurrency, Operating Systems, Distributed Systems",
    },
    {
        "category": "mutable_default",
        "description": "Replaces None sentinel initialization with a shared mutable default argument.",
        "typical_course": "Python Engineering, Software Quality",
    },
    {
        "category": "custom",
        "description": "Any deterministic search-and-replace fault mapped to a learning objective.",
        "typical_course": "Any software engineering course",
    },
]

_FAIL_LINE_RE = re.compile(r"^(?:FAIL|ERROR):\s+([A-Za-z0-9_]+)\s+\(", re.MULTILINE)


def list_fault_catalog() -> list[dict[str, str]]:
    """Return built-in pedagogical fault categories."""
    return list(FAULT_CATALOG)


def load_fault_specs(spec_path: str | Path) -> list[FaultSpec]:
    """Load fault specifications from a JSON file."""
    data = json.loads(Path(spec_path).read_text(encoding="utf-8"))
    raw_list = data.get("faults", data) if isinstance(data, dict) else data
    specs: list[FaultSpec] = []
    for item in raw_list:
        specs.append(
            FaultSpec(
                fault_id=str(item["fault_id"]),
                category=str(item.get("category", "custom")),
                learning_objective=str(item.get("learning_objective", "")),
                target_file=str(item["target_file"]),
                search_text=str(item["search_text"]),
                replace_text=str(item["replace_text"]),
                expected_failing_tests=list(item.get("expected_failing_tests", [])),
                hint=str(item.get("hint", "")),
            )
        )
    return specs


def _run_unittest(workdir: Path, test_file: str, timeout_sec: int = 10) -> tuple[bool, list[str], str]:
    proc = subprocess.run(
        [sys.executable, "-m", "unittest", "-v", test_file],
        cwd=str(workdir),
        capture_output=True,
        text=True,
        timeout=timeout_sec,
    )
    output = (proc.stdout + "\n" + proc.stderr).strip()
    failed = sorted(set(_FAIL_LINE_RE.findall(output)))
    return proc.returncode == 0, failed, output


def _make_diff(rel_file: str, original: str, mutated: str) -> str:
    return "\n".join(
        difflib.unified_diff(
            original.splitlines(),
            mutated.splitlines(),
            fromfile=f"clean/{rel_file}",
            tofile=f"buggy/{rel_file}",
            lineterm="",
        )
    )


def verify_fault_injection(
    project_dir: str | Path,
    test_file: str,
    faults: list[FaultSpec],
    timeout_sec: int = 10,
) -> FaultLabReport:
    """Inject each fault in isolation inside a temp copy and verify surgical test failure & clean restore."""
    src_root = Path(project_dir).resolve()
    if not src_root.exists() or not src_root.is_dir():
        raise FileNotFoundError(f"Project directory not found: {src_root}")

    results: list[FaultVerificationResult] = []
    with tempfile.TemporaryDirectory() as tmp:
        workdir = Path(tmp) / "project"
        shutil.copytree(src_root, workdir)

        base_ok, _, _ = _run_unittest(workdir, test_file, timeout_sec=timeout_sec)
        if not base_ok:
            return FaultLabReport(
                project_dir=str(src_root),
                test_file=test_file,
                baseline_passed=False,
                total_faults=len(faults),
                isolated_faults=0,
                results=[],
            )

        for spec in faults:
            target = workdir / spec.target_file
            if not target.exists():
                results.append(
                    FaultVerificationResult(
                        fault_id=spec.fault_id,
                        category=spec.category,
                        learning_objective=spec.learning_objective,
                        target_file=spec.target_file,
                        applied=False,
                        baseline_passed=True,
                        failing_tests=[],
                        expected_failing_tests=spec.expected_failing_tests,
                        unexpected_failures=[],
                        missed_expected_failures=spec.expected_failing_tests,
                        isolated=False,
                        restore_passed=False,
                        unified_diff="",
                        hint=spec.hint,
                        error=f"Target file not found: {spec.target_file}",
                    )
                )
                continue

            original = target.read_text(encoding="utf-8")
            occurrences = original.count(spec.search_text)
            if occurrences != 1:
                results.append(
                    FaultVerificationResult(
                        fault_id=spec.fault_id,
                        category=spec.category,
                        learning_objective=spec.learning_objective,
                        target_file=spec.target_file,
                        applied=False,
                        baseline_passed=True,
                        failing_tests=[],
                        expected_failing_tests=spec.expected_failing_tests,
                        unexpected_failures=[],
                        missed_expected_failures=spec.expected_failing_tests,
                        isolated=False,
                        restore_passed=False,
                        unified_diff="",
                        hint=spec.hint,
                        error=f"search_text matched {occurrences} times (must match exactly 1).",
                    )
                )
                continue

            mutated = original.replace(spec.search_text, spec.replace_text, 1)
            diff_text = _make_diff(spec.target_file, original, mutated)

            target.write_text(mutated, encoding="utf-8")
            try:
                passed, failing, _ = _run_unittest(workdir, test_file, timeout_sec=timeout_sec)
            finally:
                target.write_text(original, encoding="utf-8")

            restore_ok, _, _ = _run_unittest(workdir, test_file, timeout_sec=timeout_sec)

            expected_set = set(spec.expected_failing_tests)
            failing_set = set(failing)
            if expected_set:
                unexpected = sorted(failing_set - expected_set)
                missed = sorted(expected_set - failing_set)
                isolated = (not passed) and (not unexpected) and (not missed)
            else:
                unexpected = []
                missed = []
                isolated = not passed and len(failing_set) > 0

            results.append(
                FaultVerificationResult(
                    fault_id=spec.fault_id,
                    category=spec.category,
                    learning_objective=spec.learning_objective,
                    target_file=spec.target_file,
                    applied=True,
                    baseline_passed=True,
                    failing_tests=failing,
                    expected_failing_tests=spec.expected_failing_tests,
                    unexpected_failures=unexpected,
                    missed_expected_failures=missed,
                    isolated=isolated,
                    restore_passed=restore_ok,
                    unified_diff=diff_text,
                    hint=spec.hint,
                )
            )

    isolated_count = sum(1 for r in results if r.isolated and r.restore_passed)
    return FaultLabReport(
        project_dir=str(src_root),
        test_file=test_file,
        baseline_passed=True,
        total_faults=len(faults),
        isolated_faults=isolated_count,
        results=results,
    )


def build_student_lab(
    project_dir: str | Path,
    faults: list[FaultSpec],
    output_dir: str | Path,
) -> dict[str, Any]:
    """Emit a buggy student starter copy and an instructor solution guide into output_dir."""
    src_root = Path(project_dir).resolve()
    out_root = Path(output_dir).resolve()
    student_dir = out_root / "student_project"
    if student_dir.exists():
        shutil.rmtree(student_dir)
    out_root.mkdir(parents=True, exist_ok=True)
    shutil.copytree(src_root, student_dir)

    applied_patches: list[dict[str, str]] = []
    for spec in faults:
        target = student_dir / spec.target_file
        if not target.exists():
            continue
        original = target.read_text(encoding="utf-8")
        if original.count(spec.search_text) != 1:
            continue
        mutated = original.replace(spec.search_text, spec.replace_text, 1)
        target.write_text(mutated, encoding="utf-8")
        applied_patches.append(
            {
                "fault_id": spec.fault_id,
                "category": spec.category,
                "target_file": spec.target_file,
                "learning_objective": spec.learning_objective,
                "hint": spec.hint,
                "solution_diff": _make_diff(spec.target_file, mutated, original),
            }
        )

    sheet_lines = [
        "# Debugging Lab Sheet",
        "",
        "Your mission is to diagnose and fix the injected defects so the entire test suite passes.",
        "",
        "## Learning Objectives",
    ]
    for p in applied_patches:
        sheet_lines.append(f"- **{p['fault_id']}** (`{p['category']}`): {p['learning_objective']}")
        if p["hint"]:
            sheet_lines.append(f"  - Hint: {p['hint']}")
    (out_root / "LAB_SHEET.md").write_text("\n".join(sheet_lines) + "\n", encoding="utf-8")
    (out_root / "INSTRUCTOR_KEY.json").write_text(json.dumps(applied_patches, indent=2), encoding="utf-8")

    return {
        "student_dir": str(student_dir),
        "lab_sheet": str(out_root / "LAB_SHEET.md"),
        "instructor_key": str(out_root / "INSTRUCTOR_KEY.json"),
        "faults_applied": len(applied_patches),
    }
