from __future__ import annotations
import argparse, json
from pathlib import Path
from .engine import audit_defense_readiness


def main() -> None:
    p = argparse.ArgumentParser(description="Audit defense readiness.")
    p.add_argument("submissions_json", help="Path to submissions JSON.")
    args = p.parse_args()
    data = json.loads(Path(args.submissions_json).read_text(encoding="utf-8"))
    print(json.dumps(audit_defense_readiness(data), indent=2))


if __name__ == "__main__":
    main()
