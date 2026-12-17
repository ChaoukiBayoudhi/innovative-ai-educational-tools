"""Zero-dependency CLI entrypoint for course-sync-mcp."""

from __future__ import annotations

import argparse
import json
import sys

from .engine import (
    check_sync_status,
    generate_sync_diff,
    save_lockfile,
    verify_against_lockfile,
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="course-sync-cli",
        description="Check semantic anchor synchronization, version drift, and bilingual glossary coverage.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_chk = sub.add_parser("check", help="Run full pedagogical sync check.")
    p_chk.add_argument("course_dir")
    p_chk.add_argument("--roles", nargs="*", default=None, help="Required roles (default: notes slides summary).")

    p_df = sub.add_parser("diff", help="Emit targeted unified diffs for stale anchors.")
    p_df.add_argument("course_dir")
    p_df.add_argument("--anchor", default=None)

    p_lk = sub.add_parser("lock", help="Save canonical anchor hash lockfile.")
    p_lk.add_argument("course_dir")
    p_lk.add_argument("--output", default=None)

    p_vf = sub.add_parser("verify-lock", help="Verify current course against saved lockfile.")
    p_vf.add_argument("course_dir")
    p_vf.add_argument("--lockfile", default=None)

    args = parser.parse_args(argv)
    if args.command == "check":
        report = check_sync_status(args.course_dir, required_roles=args.roles)
        print(json.dumps(report.to_dict(), indent=2))
    elif args.command == "diff":
        print(json.dumps(generate_sync_diff(args.course_dir, anchor_id=args.anchor), indent=2))
    elif args.command == "lock":
        out = save_lockfile(args.course_dir, lock_path=args.output)
        print(json.dumps({"lockfile": str(out)}, indent=2))
    elif args.command == "verify-lock":
        print(json.dumps(verify_against_lockfile(args.course_dir, lock_path=args.lockfile), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
