from __future__ import annotations
import argparse, json
from pathlib import Path
from .engine import audit_student_deadlines


def main() -> None:
    p = argparse.ArgumentParser(description="Audit student deadline congestion.")
    p.add_argument("assessments_json", help="Path to assessments JSON.")
    args = p.parse_args()
    data = json.loads(Path(args.assessments_json).read_text(encoding="utf-8"))
    print(json.dumps(audit_student_deadlines(data), indent=2))


if __name__ == "__main__":
    main()
