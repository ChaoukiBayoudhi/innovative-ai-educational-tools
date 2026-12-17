from __future__ import annotations
import argparse, json, sys
from pathlib import Path
from .engine import audit_rubric_ambiguity, compute_inter_rater_reliability

def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="rubric-calibrator-cli")
    sub = p.add_subparsers(dest="cmd", required=True)
    p1 = sub.add_parser("kappa")
    p1.add_argument("scores_json")
    p2 = sub.add_parser("audit")
    p2.add_argument("rubric_json")
    args = p.parse_args(argv)
    data = json.loads(Path(args.scores_json if args.cmd == "kappa" else args.rubric_json).read_text(encoding="utf-8"))
    if args.cmd == "kappa":
        print(json.dumps(compute_inter_rater_reliability(data["rater_a"], data["rater_b"]), indent=2))
    else:
        print(json.dumps(audit_rubric_ambiguity(data.get("criteria", data)), indent=2))
    return 0
