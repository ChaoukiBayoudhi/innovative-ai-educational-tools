from __future__ import annotations
import argparse, json, sys
from pathlib import Path
from .engine import score_cbm_responses

def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="cbm-calibration-cli")
    p.add_argument("responses_json")
    args = p.parse_args(argv)
    data = json.loads(Path(args.responses_json).read_text(encoding="utf-8"))
    recs = data.get("responses", data) if isinstance(data, dict) else data
    print(json.dumps(score_cbm_responses(recs), indent=2))
    return 0
