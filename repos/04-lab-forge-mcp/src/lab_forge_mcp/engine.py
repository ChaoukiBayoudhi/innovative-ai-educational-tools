"""Core engine for scaffolding, misconception mutation testing, and AI-resistance auditing."""

from __future__ import annotations

import ast
import copy
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

from .models import AiResistanceReport, MutantResult, MutationAuditReport, ScaffoldResult

_TEXTBOOK_PATTERNS = (
    r"\bfibonacci\b",
    r"\bfactorial\b",
    r"\bbubble sort\b",
    r"\bmerge sort\b",
    r"\bquick ?sort\b",
    r"\bbinary search\b",
    r"\bpalindrome\b",
    r"\bfizzbuzz\b",
    r"\bto[- ]?do list\b",
    r"\bhello world\b",
    r"\blinked list\b",
    r"\bbalanced parentheses\b",
)

_RESISTANCE_CHECKS: list[tuple[str, str, int]] = [
    (r"\b(debug|diagnose|fault|bug|fix the failing|root cause)\b", "requires_debugging_existing_state", 18),
    (r"\b(trace|runtime|log|stack trace|memory|latency|profil)\b", "requires_runtime_evidence_or_trace", 15),
    (r"\b(trade[- ]?off|justify|defend|explain why|compare .* and)\b", "requires_architectural_justification", 16),
    (r"\b(invariant|edge case|boundary|overflow|concurrency|race condition|idempoten)\b", "tests_subtle_invariants_or_edges", 14),
    (r"\b(write tests|unit test|mutation|adversarial|counterexample|property[- ]based)\b", "requires_student_authored_verification", 14),
    (r"\b(oral|viva|walkthrough|modify live|perturb|what breaks if)\b", "includes_live_defense_or_perturbation", 16),
    (r"\b(multi[- ]file|integrate|existing repo|legacy|adapter|contract)\b", "requires_multi_file_integration", 12),
]


def _extract_docstring_node(body: list[ast.stmt]) -> ast.Expr | None:
    if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant):
        if isinstance(body[0].value.value, str):
            return body[0]
    return None


def generate_scaffold(solution_path: str | Path, difficulty: str = "medium") -> ScaffoldResult:
    """Generate calibrated starter code with TODO gaps from a Python reference solution."""
    path = Path(solution_path).resolve()
    source = path.read_text(encoding="utf-8")
    tree = ast.parse(source, filename=str(path))
    diff = difficulty.lower().strip()
    if diff not in {"guided", "medium", "open"}:
        raise ValueError("difficulty must be one of: guided, medium, open")

    scaffolded_names: list[str] = []
    todo_count = 0

    class Scaffolder(ast.NodeTransformer):
        def visit_FunctionDef(self, node: ast.FunctionDef) -> ast.AST:
            nonlocal todo_count
            # Keep private helpers in guided mode only
            if node.name.startswith("_") and diff == "guided":
                return node
            scaffolded_names.append(node.name)
            todo_count += 1

            doc = _extract_docstring_node(node.body)
            new_body: list[ast.stmt] = []
            if doc is not None:
                new_body.append(doc)

            hint = f"Implement {node.name}"
            if diff == "guided":
                hint = f"Step-by-step: implement {node.name} using the contract described in the docstring."
            raise_stmt = ast.Raise(
                exc=ast.Call(
                    func=ast.Name(id="NotImplementedError", ctx=ast.Load()),
                    args=[ast.Constant(value=f"TODO(student): {hint}")],
                    keywords=[],
                ),
                cause=None,
            )
            new_body.append(raise_stmt)
            node.body = new_body
            return node

    transformed = Scaffolder().visit(copy.deepcopy(tree))
    ast.fix_missing_locations(transformed)
    starter_code = ast.unparse(transformed) + "\n"

    return ScaffoldResult(
        source_file=str(path),
        difficulty=diff,
        functions_scaffolded=scaffolded_names,
        todo_count=todo_count,
        starter_code=starter_code,
    )


def _line_text(lines: list[str], line_no: int) -> str:
    if 1 <= line_no <= len(lines):
        return lines[line_no - 1].strip()
    return ""


def generate_misconception_mutants(
    solution_path: str | Path, max_mutants: int = 20
) -> list[tuple[MutantResult, str]]:
    """Build pedagogically targeted AST mutants representing common student bugs."""
    path = Path(solution_path).resolve()
    source = path.read_text(encoding="utf-8")
    lines = source.splitlines()
    tree = ast.parse(source, filename=str(path))

    candidates: list[tuple[MutantResult, str]] = []
    counter = 0

    def record(category: str, misconception: str, line_no: int, mutated_tree: ast.AST) -> None:
        nonlocal counter
        if len(candidates) >= max_mutants:
            return
        counter += 1
        ast.fix_missing_locations(mutated_tree)
        try:
            mutated_code = ast.unparse(mutated_tree) + "\n"
            ast.parse(mutated_code)
        except Exception:
            return
        mut_lines = mutated_code.splitlines()
        before = _line_text(lines, line_no)
        after = _line_text(mut_lines, min(line_no, len(mut_lines)))
        if before == after:
            after = f"<{category} applied near line {line_no}>"
        spec = MutantResult(
            id=f"M{counter:02d}",
            category=category,
            misconception=misconception,
            line_no=line_no,
            before=before,
            after=after,
            status="pending",
        )
        candidates.append((spec, mutated_code))

    # Walk nodes in deterministic order and collect single-site mutations
    nodes = list(ast.walk(tree))
    for node_idx, node in enumerate(nodes):
        if len(candidates) >= max_mutants:
            break

        # 1) Comparison boundary flips (<= <-> <, >= <-> >, == <-> !=)
        if isinstance(node, ast.Compare) and len(node.ops) == 1:
            op = node.ops[0]
            flip_map: dict[type[ast.cmpop], tuple[ast.cmpop, str, str]] = {
                ast.LtE: (ast.Lt(), "off_by_one", "Confuses inclusive (<=) with strict (<) upper bound."),
                ast.Lt: (ast.LtE(), "off_by_one", "Confuses strict (<) with inclusive (<=) upper bound."),
                ast.GtE: (ast.Gt(), "off_by_one", "Confuses inclusive (>=) with strict (>) lower bound."),
                ast.Gt: (ast.GtE(), "off_by_one", "Confuses strict (>) with inclusive (>=) lower bound."),
                ast.Eq: (ast.NotEq(), "comparison_flip", "Inverts equality check (== vs !=)."),
            }
            if type(op) in flip_map:
                new_op, cat, desc = flip_map[type(op)]
                clone = copy.deepcopy(tree)
                target = list(ast.walk(clone))[node_idx]
                if isinstance(target, ast.Compare):
                    target.ops[0] = new_op
                    record(cat, desc, getattr(node, "lineno", 1), clone)

        # 2) Arithmetic operator swap (+ <-> -, * -> +)
        elif isinstance(node, ast.BinOp):
            op_map: dict[type[ast.operator], tuple[ast.operator, str, str]] = {
                ast.Add: (ast.Sub(), "operator_swap", "Uses subtraction instead of addition (sign/update error)."),
                ast.Sub: (ast.Add(), "operator_swap", "Uses addition instead of subtraction (sign/update error)."),
                ast.Mult: (ast.Add(), "operator_swap", "Confuses multiplication with addition."),
            }
            if type(node.op) in op_map:
                new_op, cat, desc = op_map[type(node.op)]
                clone = copy.deepcopy(tree)
                target = list(ast.walk(clone))[node_idx]
                if isinstance(target, ast.BinOp):
                    target.op = new_op
                    record(cat, desc, getattr(node, "lineno", 1), clone)

        # 3) Boolean logic swap (and <-> or)
        elif isinstance(node, ast.BoolOp):
            if isinstance(node.op, (ast.And, ast.Or)):
                new_op = ast.Or() if isinstance(node.op, ast.And) else ast.And()
                clone = copy.deepcopy(tree)
                target = list(ast.walk(clone))[node_idx]
                if isinstance(target, ast.BoolOp):
                    target.op = new_op
                    record(
                        "logic_flip",
                        "Confuses conjunction (and) with disjunction (or) in guard condition.",
                        getattr(node, "lineno", 1),
                        clone,
                    )

        # 4) range(stop) off-by-one -> range(stop - 1)
        elif (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id == "range"
            and len(node.args) == 1
        ):
            clone = copy.deepcopy(tree)
            target = list(ast.walk(clone))[node_idx]
            if isinstance(target, ast.Call):
                orig_arg = target.args[0]
                target.args[0] = ast.BinOp(left=orig_arg, op=ast.Sub(), right=ast.Constant(value=1))
                record(
                    "off_by_one",
                    "Stops loop one iteration early: range(n - 1) instead of range(n).",
                    getattr(node, "lineno", 1),
                    clone,
                )

    return candidates


def _run_test_file(workdir: Path, test_filename: str, timeout_sec: int) -> tuple[bool, str]:
    try:
        proc = subprocess.run(
            [sys.executable, "-m", "unittest", test_filename],
            cwd=str(workdir),
            capture_output=True,
            text=True,
            timeout=timeout_sec,
        )
        out = (proc.stdout + "\n" + proc.stderr).strip()
        excerpt = out[-320:] if len(out) > 320 else out
        return proc.returncode == 0, excerpt
    except subprocess.TimeoutExpired:
        return False, f"Timed out after {timeout_sec}s"


def run_mutation_audit(
    solution_path: str | Path,
    test_path: str | Path,
    max_mutants: int = 20,
    timeout_sec: int = 5,
) -> MutationAuditReport:
    """Execute generated misconception mutants against a unittest test file inside an isolated temp sandbox."""
    sol = Path(solution_path).resolve()
    tst = Path(test_path).resolve()
    if not sol.exists():
        raise FileNotFoundError(f"Solution file not found: {sol}")
    if not tst.exists():
        raise FileNotFoundError(f"Test file not found: {tst}")

    mutants = generate_misconception_mutants(sol, max_mutants=max_mutants)
    results: list[MutantResult] = []

    with tempfile.TemporaryDirectory() as tmp:
        workdir = Path(tmp)
        shutil.copy2(sol, workdir / sol.name)
        shutil.copy2(tst, workdir / tst.name)

        base_ok, base_out = _run_test_file(workdir, tst.name, timeout_sec)
        if not base_ok:
            return MutationAuditReport(
                solution_file=str(sol),
                test_file=str(tst),
                baseline_passed=False,
                baseline_output=base_out,
                total_mutants=0,
                killed_mutants=0,
                survived_mutants=0,
                mutation_score=0.0,
                mutants=[],
            )

        killed = 0
        survived = 0
        for spec, mutated_code in mutants:
            (workdir / sol.name).write_text(mutated_code, encoding="utf-8")
            passed, excerpt = _run_test_file(workdir, tst.name, timeout_sec)
            if "Timed out after" in excerpt:
                status = "timeout"
                killed += 1  # infinite loop caught by timeout
            elif not passed:
                status = "killed"
                killed += 1
            else:
                status = "survived"
                survived += 1
            results.append(
                MutantResult(
                    id=spec.id,
                    category=spec.category,
                    misconception=spec.misconception,
                    line_no=spec.line_no,
                    before=spec.before,
                    after=spec.after,
                    status=status,
                    output_excerpt=excerpt,
                )
            )

    total = len(results)
    score = (killed / total) if total > 0 else 0.0
    return MutationAuditReport(
        solution_file=str(sol),
        test_file=str(tst),
        baseline_passed=True,
        baseline_output=base_out,
        total_mutants=total,
        killed_mutants=killed,
        survived_mutants=survived,
        mutation_score=score,
        mutants=results,
    )


def audit_ai_resistance(lab_prompt: str, solution_path: str | Path | None = None) -> AiResistanceReport:
    """Heuristically score how resistant a lab prompt is to trivial zero-shot LLM copy-paste."""
    text = lab_prompt.lower()
    score = 25
    trivial_signals: list[str] = []
    resist_signals: list[str] = []
    proposals: list[str] = []

    for pat in _TEXTBOOK_PATTERNS:
        if re.search(pat, text):
            label = pat.replace(r"\b", "")
            trivial_signals.append(f"textbook_problem:{label}")
            score -= 12

    for pat, label, pts in _RESISTANCE_CHECKS:
        if re.search(pat, text):
            resist_signals.append(label)
            score += pts

    if solution_path:
        sol_path = Path(solution_path).resolve()
        if sol_path.exists():
            tree = ast.parse(sol_path.read_text(encoding="utf-8"))
            funcs = [n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)]
            if len(funcs) == 1:
                trivial_signals.append("single_isolated_function")
                score -= 10
            elif len(funcs) >= 3:
                resist_signals.append("multi_function_decomposition")
                score += 8

    score = max(0, min(100, score))
    if score < 40:
        risk = "high"
    elif score < 70:
        risk = "medium"
    else:
        risk = "low"

    if "requires_debugging_existing_state" not in resist_signals:
        proposals.append(
            "Convert at least one greenfield coding task into debugging a subtly broken starter implementation with real runtime traces."
        )
    if "requires_architectural_justification" not in resist_signals:
        proposals.append(
            "Require a 3-sentence design justification comparing two trade-offs (e.g., time/space, consistency/latency, security/usability)."
        )
    if "requires_student_authored_verification" not in resist_signals:
        proposals.append(
            "Grade students partly on writing adversarial edge-case tests that kill instructor-injected misconception mutants."
        )
    if "includes_live_defense_or_perturbation" not in resist_signals:
        proposals.append(
            "Add a live perturbation follow-up ('What breaks if constraint X is removed or input scales 100x?')."
        )

    return AiResistanceReport(
        resistance_score=score,
        copy_paste_risk=risk,
        triviality_signals=trivial_signals,
        resistance_signals=resist_signals,
        redesign_proposals=proposals,
    )
