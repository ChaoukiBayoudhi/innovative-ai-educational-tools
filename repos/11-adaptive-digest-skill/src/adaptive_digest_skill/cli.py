from __future__ import annotations
import argparse, json, sys
from pathlib import Path
from .engine import build_asymmetric_digest

def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="adaptive-digest-cli")
    p.add_argument("topics_json")
    p.add_argument("error_logs_json")
    p.add_argument("--format", choices=["json", "markdown"], default="markdown")
    args = p.parse_args(argv)
    topics = json.loads(Path(args.topics_json).read_text(encoding="utf-8"))
    logs = json.loads(Path(args.error_logs_json).read_text(encoding="utf-8"))
    t_list = topics.get("topics", topics) if isinstance(topics, dict) else topics
    l_list = logs.get("logs", logs) if isinstance(logs, dict) else logs
    res = build_asymmetric_digest(t_list, l_list)
    print(res["markdown_digest"] if args.format == "markdown" else json.dumps(res, indent=2))
    return 0

if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
