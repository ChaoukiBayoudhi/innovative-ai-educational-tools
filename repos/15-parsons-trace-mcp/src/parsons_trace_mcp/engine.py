"""Build verified Parsons problems (shuffled lines + distractors) and exact Python trace tables."""

from __future__ import annotations

import random
import sys
from typing import Any


def build_parsons_problem(
    code: str,
    seed: int = 42,
    distractors: list[str] | None = None,
) -> dict[str, Any]:
    """Convert clean Python code into a shuffled Parsons problem with exact indent-free answer key."""
    raw_lines = [ln.rstrip() for ln in code.splitlines() if ln.strip() and not ln.strip().startswith("#")]
    solution_order: list[dict[str, Any]] = []
    blocks: list[dict[str, Any]] = []

    for idx, ln in enumerate(raw_lines, start=1):
        indent = (len(ln) - len(ln.lstrip(" "))) // 4
        bid = f"L{idx:02d}"
        solution_order.append({"id": bid, "indent": indent, "text": ln.strip()})
        blocks.append({"id": bid, "text": ln.strip(), "is_distractor": False})

    for d_idx, d_line in enumerate(distractors or [], start=1):
        blocks.append({"id": f"D{d_idx:02d}", "text": d_line.strip(), "is_distractor": True})

    rng = random.Random(seed)
    shuffled = list(blocks)
    rng.shuffle(shuffled)
    return {
        "seed": seed,
        "line_count": len(raw_lines),
        "distractor_count": len(distractors or []),
        "shuffled_blocks": [{"id": b["id"], "text": b["text"]} for b in shuffled],
        "answer_key": solution_order,
        "distractor_ids": [b["id"] for b in blocks if b["is_distractor"]],
    }


def generate_trace_table(
    code: str,
    func_name: str,
    args: tuple[Any, ...] = (),
    max_steps: int = 40,
) -> dict[str, Any]:
    """Execute a Python function under sys.settrace to capture an exact step-by-step variable trace table."""
    ns: dict[str, Any] = {}
    exec(compile(code, "<trace_snippet>", "exec"), ns)
    fn = ns[func_name]
    rows: list[dict[str, Any]] = []

    def tracer(frame: Any, event: str, arg: Any) -> Any:
        if frame.f_code.co_filename != "<trace_snippet>":
            return tracer
        if len(rows) >= max_steps:
            return None
        if event == "line":
            snapshot = {k: repr(v) for k, v in sorted(frame.f_locals.items()) if not k.startswith("__")}
            rows.append({"step": len(rows) + 1, "line": frame.f_lineno, "locals": snapshot})
        return tracer

    prev = sys.gettrace()
    sys.settrace(tracer)
    try:
        ret = fn(*args)
    finally:
        sys.settrace(prev)

    return {
        "function": func_name,
        "args": [repr(a) for a in args],
        "return_value": repr(ret),
        "step_count": len(rows),
        "trace_rows": rows,
    }
