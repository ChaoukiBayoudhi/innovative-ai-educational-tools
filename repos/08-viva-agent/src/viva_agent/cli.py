from __future__ import annotations

import argparse
import json
import sys

from .engine import evaluate_defense_answer, generate_viva_script


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="viva-agent-cli")
    sub = parser.add_subparsers(dest="command", required=True)
    p_sc = sub.add_parser("script")
    p_sc.add_argument("submission_path")
    p_sc.add_argument("--minutes", type=int, default=5)
    p_sc.add_argument("--max-questions", type=int, default=5)
    p_ev = sub.add_parser("evaluate")
    p_ev.add_argument("answer_text")
    p_ev.add_argument("--confidence", type=int, default=3)
    args = parser.parse_args(argv)
    if args.command == "script":
        print(json.dumps(generate_viva_script(args.submission_path, args.minutes, args.max_questions), indent=2))
    else:
        print(json.dumps(evaluate_defense_answer(args.answer_text, args.confidence), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
