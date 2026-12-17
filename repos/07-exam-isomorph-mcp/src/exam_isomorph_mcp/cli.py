"""Zero-dependency CLI entrypoint for exam-isomorph-mcp."""

from __future__ import annotations

import argparse
import json
import sys

from .engine import export_variants_latex, generate_and_verify_variants, list_templates


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="exam-isomorph-cli",
        description="Generate structurally equivalent parametric exam variants and verify fairness.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("templates", help="List built-in parametric exam templates.")

    p_gen = sub.add_parser("generate", help="Generate and verify isomorphic variants.")
    p_gen.add_argument("template_id")
    p_gen.add_argument("--count", type=int, default=3)
    p_gen.add_argument("--seed", type=int, default=42)
    p_gen.add_argument("--max-den", type=int, default=64)
    p_gen.add_argument("--format", choices=["json", "latex"], default="json")

    args = parser.parse_args(argv)
    if args.command == "templates":
        print(json.dumps(list_templates(), indent=2))
    elif args.command == "generate":
        report = generate_and_verify_variants(
            args.template_id, count=args.count, seed=args.seed, max_denominator=args.max_den
        )
        if args.format == "latex":
            print(export_variants_latex(report))
        else:
            print(json.dumps(report.to_dict(), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
