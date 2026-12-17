"""MCP server exposing bug-lab-mcp tools via FastMCP (stdio)."""

from __future__ import annotations

import json
import sys
from typing import Any

from .engine import (
    build_student_lab,
    list_fault_catalog,
    load_fault_specs,
    verify_fault_injection,
)


def _create_fastmcp_server() -> Any:
    try:
        from mcp.server.fastmcp import FastMCP  # type: ignore[import-not-found]
    except ImportError as exc:
        raise RuntimeError(
            "The 'mcp' package is required to run the MCP server. "
            "Install it with: pip install -e '.[mcp]' "
            "or use the zero-dependency CLI: bug-lab-cli"
        ) from exc

    mcp = FastMCP("bug-lab-mcp")

    @mcp.tool()
    def tool_list_fault_catalog() -> str:
        """List built-in pedagogical fault categories (off_by_one, sql_injection, n_plus_one, etc.)."""
        return json.dumps(list_fault_catalog(), indent=2)

    @mcp.tool()
    def tool_verify_fault_injection(
        project_dir: str, test_file: str, fault_spec_json: str, timeout_sec: int = 10
    ) -> str:
        """Inject each fault in isolation inside a temp copy and verify only targeted tests fail."""
        specs = load_fault_specs(fault_spec_json)
        return json.dumps(
            verify_fault_injection(project_dir, test_file, specs, timeout_sec=timeout_sec).to_dict(),
            indent=2,
        )

    @mcp.tool()
    def tool_build_student_lab(
        project_dir: str, fault_spec_json: str, output_dir: str
    ) -> str:
        """Emit student_project/, LAB_SHEET.md, and INSTRUCTOR_KEY.json from a clean project + fault spec."""
        specs = load_fault_specs(fault_spec_json)
        return json.dumps(build_student_lab(project_dir, specs, output_dir), indent=2)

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
