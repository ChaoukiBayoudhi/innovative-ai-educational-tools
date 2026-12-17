from __future__ import annotations
import argparse, json
from pathlib import Path
from .engine import audit_degree_progress


def main() -> None:
    p = argparse.ArgumentParser(description="Audit ECTS/LMD degree progress.")
    p.add_argument("record_json", help="Path to student record JSON.")
    p.add_argument("--rules", help="Optional degree rules JSON path.")
    args = p.parse_args()
    rec = json.loads(Path(args.record_json).read_text(encoding="utf-8"))
    rules = json.loads(Path(args.rules).read_text(encoding="utf-8")) if args.rules else None
    print(json.dumps(audit_degree_progress(rec, rules), indent=2))


if __name__ == "__main__":
    main()
