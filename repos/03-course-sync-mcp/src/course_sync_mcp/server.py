"""MCP server exposing course-sync-mcp tools via FastMCP (stdio)."""

from __future__ import annotations

import json
import sys
from typing import Any

from .engine import (
    check_sync_status,
    generate_sync_diff,
    save_lockfile,
    verify_against_lockfile,
)


def _create_fastmcp_server() -> Any:
    try:
        from mcp.server.fastmcp import FastMCP  # type: ignore[import-not-found]
    except ImportError as exc:
        raise RuntimeError(
            "The 'mcp' package is required to run the MCP server. "
            "Install it with: pip install -e '.[mcp]' "
            "or use the zero-dependency CLI: course-sync-cli"
        ) from exc

    mcp = FastMCP("course-sync-mcp")

    @mcp.tool()
    def tool_check_sync_status(
        course_dir: str, required_roles: list[str] | None = None
    ) -> str:
        """Scan a course repo for stale anchors, missing companion roles, version drift, and glossary gaps."""
        report = check_sync_status(course_dir, required_roles=required_roles)
        return json.dumps(report.to_dict(), indent=2)

    @mcp.tool()
    def tool_generate_sync_diff(course_dir: str, anchor_id: str | None = None) -> str:
        """Emit targeted unified diffs comparing source-of-truth anchors against stale companion copies."""
        return json.dumps(generate_sync_diff(course_dir, anchor_id=anchor_id), indent=2)

    @mcp.tool()
    def tool_save_sync_lockfile(course_dir: str, lock_path: str | None = None) -> str:
        """Snapshot canonical anchor hashes to a .course-sync.lock.json lockfile."""
        out = save_lockfile(course_dir, lock_path=lock_path)
        return json.dumps({"lockfile": str(out)}, indent=2)

    @mcp.tool()
    def tool_verify_sync_lockfile(course_dir: str, lock_path: str | None = None) -> str:
        """Verify current canonical anchors against a saved lockfile."""
        return json.dumps(verify_against_lockfile(course_dir, lock_path=lock_path), indent=2)

    return mcp

def main(argv: list[str] | None = None) -> int:
    """Run the MCP server over stdio (default) or Streamable HTTP."""
    import argparse

    parser = argparse.ArgumentParser(description=__doc__ or "MCP server")
    parser.add_argument(
        "--transport",
        choices=("stdio", "http"),
        default="stdio",
        help="MCP transport (default: stdio)",
    )
    parser.add_argument("--port", type=int, default=8000, help="HTTP port when --transport http")
    parser.add_argument("--host", default="127.0.0.1", help="HTTP host when --transport http")
    args = parser.parse_args(argv)

    try:
        server = _create_fastmcp_server()
    except RuntimeError as exc:
        print(str(exc), file=sys.stderr)
        return 1

    if args.transport == "stdio":
        server.run()
        return 0

    # Streamable HTTP / SSE for remote connectors (ChatGPT, ngrok, etc.)
    run = getattr(server, "run", None)
    try:
        # Prefer FastMCP run(transport=...) when supported
        server.run(transport="streamable-http", host=args.host, port=args.port)
        return 0
    except TypeError:
        pass
    try:
        server.run(transport="sse", host=args.host, port=args.port)
        return 0
    except TypeError:
        print(
            "This mcp version does not support HTTP/SSE transport via run(). "
            "Upgrade mcp>=1.2.0 or use integrations/chatgpt/http_bridge.py.",
            file=sys.stderr,
        )
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
