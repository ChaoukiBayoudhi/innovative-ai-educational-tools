from __future__ import annotations
import argparse, json, sys
from .engine import lint_notation

def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="notation-lint-cli")
    p.add_argument("course_dir")
    args = p.parse_args(argv)
    print(json.dumps(lint_notation(args.course_dir), indent=2))
    return 0
