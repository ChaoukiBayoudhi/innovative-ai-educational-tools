from __future__ import annotations
import argparse, json
from pathlib import Path
from .engine import triage_grade_appeals


def main() -> None:
    p = argparse.ArgumentParser(description="Triage grade appeals.")
    p.add_argument("appeals_json", help="Path to appeals JSON.")
    args = p.parse_args()
    data = json.loads(Path(args.appeals_json).read_text(encoding="utf-8"))
    print(json.dumps(triage_grade_appeals(data), indent=2))


if __name__ == "__main__":
    main()
