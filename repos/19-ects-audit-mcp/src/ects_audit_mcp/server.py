"""MCP server for ects-audit-mcp (stdio + optional Streamable HTTP)."""

from __future__ import annotations

import json
import sys
from typing import Any

from .engine import audit_degree_progress, simulate_retake_impact


def _create_fastmcp_server() -> Any:
    try:
        from mcp.server.fastmcp import FastMCP  # type: ignore[import-not-found]
    except ImportError as exc:
        raise RuntimeError(
            "The 'mcp' package is required to run the MCP server. "
            "Install it with: pip install -e '.[mcp]' "
            "or use the zero-dependency CLI."
        ) from exc

    mcp = FastMCP("ects-audit-mcp")

    @mcp.tool()
    def tool_audit_degree_progress(student_record: dict[str, Any], degree_rules: dict[str, Any] | None = None) -> str:
        """Call engine.audit_degree_progress"""
        result = audit_degree_progress(student_record, degree_rules)
        if isinstance(result, str):
            return result
        return json.dumps(result, indent=2, default=str)

    @mcp.tool()
    def tool_simulate_retake_impact(student_record: dict[str, Any], degree_rules: dict[str, Any] | None = None, target_module_id: str | None = None, max_grade: float = 20.0) -> str:
        """Call engine.simulate_retake_impact"""
        result = simulate_retake_impact(student_record, degree_rules, target_module_id, max_grade)
        if isinstance(result, str):
            return result
        return json.dumps(result, indent=2, default=str)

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

    try:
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

