from __future__ import annotations
import argparse, json, sys
from pathlib import Path
from .engine import audit_bilingual_parity

def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="bilingual-parity-cli")
    p.add_argument("en_file")
    p.add_argument("fr_file")
    p.add_argument("--glossary-json", default=None)
    args = p.parse_args(argv)
    gl = json.loads(Path(args.glossary_json).read_text(encoding="utf-8")) if args.glossary_json else None
    print(json.dumps(audit_bilingual_parity(args.en_file, args.fr_file, gl), indent=2))
    return 0
