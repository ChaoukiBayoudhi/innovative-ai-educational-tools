from __future__ import annotations
import argparse
import json
import sys
from typing import Any

from . import engine


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Audit .tex/.md/.html course artifacts for UDL/WCAG-oriented structural accessibility issues.")
    parser.add_argument("command", help="engine function name")
    parser.add_argument("--json", dest="json_arg", default="{}", help="JSON object of kwargs")
    parser.add_argument("--file", dest="json_file", help="path to JSON kwargs")
    args = parser.parse_args(argv)
    fn = getattr(engine, args.command, None)
    if fn is None or args.command.startswith("_"):
        print(json.dumps({"error": "unknown_command", "command": args.command}), file=sys.stderr)
        return 2
    payload: dict[str, Any]
    if args.json_file:
        payload = json.loads(open(args.json_file, encoding="utf-8").read())
    else:
        payload = json.loads(args.json_arg)
    result = fn(**payload)
    print(json.dumps(result, indent=2, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
