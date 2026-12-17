from __future__ import annotations
import argparse, json, sys
from pathlib import Path
from .engine import compute_mastery_vector, generate_perturbations

def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="deep-probe-cli")
    sub = p.add_subparsers(dest="cmd", required=True)
    p1 = sub.add_parser("perturb")
    p1.add_argument("concept")
    p1.add_argument("--constraint", default="bounded memory")
    p1.add_argument("--assumption", default="inputs are stationary")
    p2 = sub.add_parser("mastery")
    p2.add_argument("records_json")
    args = p.parse_args(argv)
    if args.cmd == "perturb":
        print(json.dumps(generate_perturbations(args.concept, args.constraint, args.assumption), indent=2))
    else:
        data = json.loads(Path(args.records_json).read_text(encoding="utf-8"))
        recs = data.get("records", data) if isinstance(data, dict) else data
        print(json.dumps(compute_mastery_vector(recs), indent=2))
    return 0

if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
