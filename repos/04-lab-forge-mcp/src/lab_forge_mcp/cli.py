"""Zero-dependency CLI entrypoint for lab-forge-mcp."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .engine import audit_ai_resistance, generate_scaffold, run_mutation_audit


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="lab-forge-cli",
        description="Scaffold starter code, run misconception mutation audits, and audit lab AI resistance.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_sc = sub.add_parser("scaffold", help="Generate starter code with TODO gaps from a reference solution.")
    p_sc.add_argument("solution_path")
    p_sc.add_argument("--difficulty", choices=["guided", "medium", "open"], default="medium")
    p_sc.add_argument("--output", default=None)

    p_mu = sub.add_parser("mutate", help="Run misconception-targeted AST mutation audit against tests.")
    p_mu.add_argument("solution_path")
    p_mu.add_argument("test_path")
    p_mu.add_argument("--max-mutants", type=int, default=20)
    p_mu.add_argument("--timeout", type=int, default=5)

    p_ai = sub.add_parser("ai-audit", help="Score a lab prompt for zero-shot AI resistance.")
    p_ai.add_argument("prompt_path")
    p_ai.add_argument("--solution", default=None)

    args = parser.parse_args(argv)
    if args.command == "scaffold":
        res = generate_scaffold(args.solution_path, difficulty=args.difficulty)
        if args.output:
            Path(args.output).write_text(res.starter_code, encoding="utf-8")
        print(json.dumps(res.to_dict(), indent=2))
    elif args.command == "mutate":
        res = run_mutation_audit(
            args.solution_path,
            args.test_path,
            max_mutants=args.max_mutants,
            timeout_sec=args.timeout,
        )
        print(json.dumps(res.to_dict(), indent=2))
    elif args.command == "ai-audit":
        prompt_text = Path(args.prompt_path).read_text(encoding="utf-8")
        res = audit_ai_resistance(prompt_text, solution_path=args.solution)
        print(json.dumps(res.to_dict(), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
