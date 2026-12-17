from __future__ import annotations
import argparse, json, sys
from .engine import analyze_coverage_heatmap

def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="exam-lens-cli")
    p.add_argument("course_dir")
    p.add_argument("--format", choices=["json", "markdown"], default="markdown")
    args = p.parse_args(argv)
    res = analyze_coverage_heatmap(args.course_dir)
    print(res["markdown_heatmap"] if args.format == "markdown" else json.dumps(res, indent=2))
    return 0

if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
