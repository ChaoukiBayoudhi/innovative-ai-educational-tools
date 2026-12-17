#!/usr/bin/env python3
"""Register selected Innovative AI Educational Tools MCP servers into local AI clients.

Supports Claude Code (.mcp.json / claude mcp add), Cursor (.cursor/mcp.json),
and Gemini (settings.json mcpServers). Does not require network access.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REPOS = ROOT / "repos"


def discover_tools() -> list[dict[str, str]]:
    tools = []
    for d in sorted(REPOS.iterdir()):
        if not d.is_dir() or not d.name[:2].isdigit():
            continue
        slug = "-".join(d.name.split("-")[1:])
        src = d / "src"
        pkgs = [p for p in src.iterdir() if p.is_dir() and (p / "server.py").exists()] if src.exists() else []
        if not pkgs:
            continue
        tools.append({"dir": d.name, "slug": slug, "pkg": pkgs[0].name, "path": str(d.resolve())})
    return tools


def merge_mcp_json(path: Path, entries: dict[str, dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    data: dict = {}
    if path.exists():
        try:
            data = json.loads(path.read_text())
        except json.JSONDecodeError:
            data = {}
    servers = data.setdefault("mcpServers", {})
    servers.update(entries)
    path.write_text(json.dumps(data, indent=2) + "\n")


def main(argv: list[str] | None = None) -> int:
    tools = discover_tools()
    by_slug = {t["slug"]: t for t in tools}
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--list", action="store_true", help="List available tools")
    parser.add_argument(
        "--tools",
        nargs="*",
        default=["all"],
        help="Tool slugs to install, or 'all' (default)",
    )
    parser.add_argument("--claude", action="store_true", help="Write ~/.claude or project .mcp.json + optional claude mcp add")
    parser.add_argument("--cursor", action="store_true", help="Merge into ./.cursor/mcp.json")
    parser.add_argument("--gemini", action="store_true", help="Merge into ./integrations-hub/gemini-settings.json")
    parser.add_argument("--claude-cli", action="store_true", help="Also run `claude mcp add` when available")
    parser.add_argument("--python", default=sys.executable, help="Python interpreter for MCP command")
    args = parser.parse_args(argv)

    if args.list:
        for t in tools:
            print(f"{t['dir']:28} {t['slug']}")
        return 0

    selected = tools if "all" in args.tools else [by_slug[s] for s in args.tools if s in by_slug]
    if not selected:
        print("No tools selected.", file=sys.stderr)
        return 1
    if not (args.claude or args.cursor or args.gemini):
        args.cursor = True  # sensible default

    entries = {
        t["slug"]: {
            "command": args.python,
            "args": ["-m", f"{t['pkg']}.server"],
            "cwd": t["path"],
        }
        for t in selected
    }

    if args.cursor:
        merge_mcp_json(ROOT / ".cursor" / "mcp.json", entries)
        print(f"Updated {ROOT / '.cursor' / 'mcp.json'} ({len(entries)} servers)")

    if args.claude:
        merge_mcp_json(ROOT / ".mcp.json", entries)
        print(f"Updated {ROOT / '.mcp.json'} ({len(entries)} servers)")
        if args.claude_cli and shutil_which("claude"):
            for t in selected:
                subprocess.run(
                    ["claude", "mcp", "add", t["slug"], "--", args.python, "-m", f"{t['pkg']}.server"],
                    check=False,
                )

    if args.gemini:
        out = ROOT / "integrations-hub" / "gemini-settings.json"
        merge_mcp_json(out, entries)
        print(f"Updated {out} ({len(entries)} servers)")

    print("Done. Install each package with: pip install -e 'repos/<dir>[mcp]'")
    return 0


def shutil_which(cmd: str) -> str | None:
    from shutil import which

    return which(cmd)


if __name__ == "__main__":
    raise SystemExit(main())
