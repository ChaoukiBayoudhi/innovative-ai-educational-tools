"""Zero-dependency CLI entrypoint for slide-pacing-mcp."""

from __future__ import annotations

import argparse
import json
import sys

from .engine import analyze_deck, export_report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="slide-pacing-cli",
        description="Analyze lecture slides for intrinsic cognitive load, pacing, and drop-off zones.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_an = sub.add_parser("analyze", help="Analyze a presentation deck.")
    p_an.add_argument("deck_path")
    p_an.add_argument("--target-minutes", type=float, default=60.0)
    p_an.add_argument("--wpm", type=float, default=130.0)
    p_an.add_argument("--format", choices=["markdown", "json", "csv"], default="markdown")

    p_ov = sub.add_parser("overload", help="List only heavy/overload slides and drop-off zones.")
    p_ov.add_argument("deck_path")
    p_ov.add_argument("--target-minutes", type=float, default=60.0)
    p_ov.add_argument("--wpm", type=float, default=130.0)

    p_sp = sub.add_parser("suggest", help="Show split and active-learning checkpoint suggestions.")
    p_sp.add_argument("deck_path")
    p_sp.add_argument("--target-minutes", type=float, default=60.0)
    p_sp.add_argument("--wpm", type=float, default=130.0)

    args = parser.parse_args(argv)
    report = analyze_deck(args.deck_path, target_minutes=args.target_minutes, wpm=args.wpm)

    if args.command == "analyze":
        print(export_report(report, args.format))
    elif args.command == "overload":
        payload = {
            "overload_slides": [s.to_dict() for s in report.slides if s.severity in {"heavy", "overload"}],
            "drop_off_zones": [z.to_dict() for z in report.drop_off_zones],
        }
        print(json.dumps(payload, indent=2))
    elif args.command == "suggest":
        payload = {
            "split_suggestions": [sp.to_dict() for sp in report.split_suggestions],
            "checkpoint_suggestions": [cp.to_dict() for cp in report.checkpoint_suggestions],
        }
        print(json.dumps(payload, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
