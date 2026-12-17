from __future__ import annotations
import argparse, json
from pathlib import Path
from .engine import evaluate_attendance_standing


def main() -> None:
    p = argparse.ArgumentParser(description="Evaluate student attendance eligibility.")
    p.add_argument("records_json", help="Path to attendance records JSON.")
    args = p.parse_args()
    records = json.loads(Path(args.records_json).read_text(encoding="utf-8"))
    print(json.dumps(evaluate_attendance_standing(records), indent=2))


if __name__ == "__main__":
    main()
