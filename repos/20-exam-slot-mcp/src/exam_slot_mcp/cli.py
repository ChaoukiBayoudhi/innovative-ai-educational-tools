from __future__ import annotations
import argparse, json
from pathlib import Path
from .engine import schedule_exams


def main() -> None:
    p = argparse.ArgumentParser(description="Schedule exams with zero clashes.")
    p.add_argument("input_json", help="JSON with exams, slots, rooms, proctors.")
    args = p.parse_args()
    data = json.loads(Path(args.input_json).read_text(encoding="utf-8"))
    print(json.dumps(schedule_exams(**data), indent=2))


if __name__ == "__main__":
    main()
