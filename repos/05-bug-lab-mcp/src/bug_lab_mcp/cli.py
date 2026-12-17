"""Zero-dependency CLI entrypoint for bug-lab-mcp."""

from __future__ import annotations

import argparse
import json
import sys

from .engine import (
    build_student_lab,
    list_fault_catalog,
    load_fault_specs,
    verify_fault_injection,
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="bug-lab-cli",
        description="Deterministically inject targeted bugs and verify surgical test isolation.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("catalog", help="List built-in pedagogical fault categories.")

    p_vf = sub.add_parser("verify", help="Verify surgical isolation of faults against a test suite.")
    p_vf.add_argument("project_dir")
    p_vf.add_argument("test_file")
    p_vf.add_argument("fault_spec_json")
    p_vf.add_argument("--timeout", type=int, default=10)

    p_bd = sub.add_parser("build", help="Generate buggy student_project/, LAB_SHEET.md, and INSTRUCTOR_KEY.json.")
    p_bd.add_argument("project_dir")
    p_bd.add_argument("fault_spec_json")
    p_bd.add_argument("output_dir")

    args = parser.parse_args(argv)
    if args.command == "catalog":
        print(json.dumps(list_fault_catalog(), indent=2))
    elif args.command == "verify":
        specs = load_fault_specs(args.fault_spec_json)
        report = verify_fault_injection(args.project_dir, args.test_file, specs, timeout_sec=args.timeout)
        print(json.dumps(report.to_dict(), indent=2))
    elif args.command == "build":
        specs = load_fault_specs(args.fault_spec_json)
        print(json.dumps(build_student_lab(args.project_dir, specs, args.output_dir), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
