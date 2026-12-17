"""Zero-dependency CLI entrypoint for curriculum-graph-mcp."""

from __future__ import annotations

import argparse
import json
import sys

from .engine import (
    build_curriculum_graph,
    check_prerequisites,
    detect_forward_references,
    detect_orphan_and_drift,
    export_graph,
    get_concept_timeline,
    summarize_graph,
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="curriculum-graph-cli",
        description="Analyze concept dependencies, forward references, and drift in a course repository.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_sum = sub.add_parser("summary", help="Summarize graph metrics and issues.")
    p_sum.add_argument("course_dir")
    p_sum.add_argument("--save", help="Optional path to write full graph JSON.")

    p_fwd = sub.add_parser("forward-refs", help="Detect forward references across chapters.")
    p_fwd.add_argument("course_dir")

    p_chk = sub.add_parser("check", help="Check prerequisites for a concept.")
    p_chk.add_argument("course_dir")
    p_chk.add_argument("concept")
    p_chk.add_argument("--chapter", type=int, default=None)

    p_dr = sub.add_parser("drift", help="Detect missing defs, cycles, orphans, and removal impact.")
    p_dr.add_argument("course_dir")
    p_dr.add_argument("--removed", nargs="*", default=[], help="Concept IDs to simulate removing.")

    p_tl = sub.add_parser("timeline", help="Show concept progression timeline.")
    p_tl.add_argument("course_dir")
    p_tl.add_argument("--concept", default=None)

    p_exp = sub.add_parser("export", help="Export curriculum DAG (mermaid, dot, json).")
    p_exp.add_argument("course_dir")
    p_exp.add_argument("--format", choices=["mermaid", "dot", "json"], default="mermaid")

    args = parser.parse_args(argv)
    graph = build_curriculum_graph(args.course_dir, save_path=getattr(args, "save", None))

    if args.command == "summary":
        print(json.dumps(summarize_graph(graph), indent=2))
    elif args.command == "forward-refs":
        print(json.dumps([i.to_dict() for i in detect_forward_references(graph)], indent=2))
    elif args.command == "check":
        print(json.dumps(check_prerequisites(graph, args.concept, args.chapter), indent=2))
    elif args.command == "drift":
        print(json.dumps(detect_orphan_and_drift(graph, args.removed), indent=2))
    elif args.command == "timeline":
        print(json.dumps(get_concept_timeline(graph, args.concept), indent=2))
    elif args.command == "export":
        print(export_graph(graph, args.format))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
