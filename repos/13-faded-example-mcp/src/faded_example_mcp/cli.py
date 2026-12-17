from __future__ import annotations
import argparse, json, sys
from pathlib import Path
from .engine import generate_faded_sequence, recommend_fade_level

def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="faded-example-cli")
    sub = p.add_subparsers(dest="cmd", required=True)
    p1 = sub.add_parser("recommend")
    p1.add_argument("mastery", type=float)
    p2 = sub.add_parser("sequence")
    p2.add_argument("steps_json")
    p2.add_argument("--direction", choices=["backward", "forward"], default="backward")
    args = p.parse_args(argv)
    if args.cmd == "recommend":
        print(json.dumps(recommend_fade_level(args.mastery), indent=2))
    else:
        data = json.loads(Path(args.steps_json).read_text(encoding="utf-8"))
        print(json.dumps(generate_faded_sequence(data["title"], data["steps"], args.direction), indent=2))
    return 0
