from __future__ import annotations
import argparse, json, sys
from pathlib import Path
from .engine import diff_mental_models

def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="mental-model-cli")
    p.add_argument("reference_json")
    p.add_argument("learner_text_file")
    args = p.parse_args(argv)
    ref = json.loads(Path(args.reference_json).read_text(encoding="utf-8"))
    ref_edges = ref.get("edges", ref) if isinstance(ref, dict) else ref
    lrn_text = Path(args.learner_text_file).read_text(encoding="utf-8")
    print(json.dumps(diff_mental_models(ref_edges, lrn_text), indent=2))
    return 0

if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
