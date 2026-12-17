from __future__ import annotations
import argparse, json, sys
from pathlib import Path
from .engine import build_parsons_problem

def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="parsons-trace-cli")
    p.add_argument("source_py")
    p.add_argument("--seed", type=int, default=42)
    args = p.parse_args(argv)
    code = Path(args.source_py).read_text(encoding="utf-8")
    print(json.dumps(build_parsons_problem(code, seed=args.seed), indent=2))
    return 0
