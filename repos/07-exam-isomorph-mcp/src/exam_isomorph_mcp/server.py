"""MCP server exposing exam-isomorph-mcp tools via FastMCP (stdio)."""

from __future__ import annotations

import json
import sys
from typing import Any

from .engine import export_variants_latex, generate_and_verify_variants, list_templates


def _create_fastmcp_server() -> Any:
    try:
        from mcp.server.fastmcp import FastMCP  # type: ignore[import-not-found]
    except ImportError as exc:
        raise RuntimeError(
            "The 'mcp' package is required to run the MCP server. "
            "Install it with: pip install -e '.[mcp]' "
            "or use the zero-dependency CLI: exam-isomorph-cli"
        ) from exc

    mcp = FastMCP("exam-isomorph-mcp")

    @mcp.tool()
    def tool_list_exam_templates() -> str:
        """List built-in parametric exam templates."""
        return json.dumps(list_templates(), indent=2)

    @mcp.tool()
    def tool_generate_isomorphic_variants(
        template_id: str, count: int = 3, seed: int = 42, max_denominator: int = 64
    ) -> str:
        """Generate structurally equivalent exam variants (A, B, C, ...) and verify fairness."""
        report = generate_and_verify_variants(
            template_id, count=count, seed=seed, max_denominator=max_denominator
        )
        return json.dumps(report.to_dict(), indent=2)

    @mcp.tool()
    def tool_export_variants_latex(
        template_id: str, count: int = 3, seed: int = 42
    ) -> str:
        """Generate verified variants and export them as ready-to-compile LaTeX sections."""
        report = generate_and_verify_variants(template_id, count=count, seed=seed)
        return export_variants_latex(report)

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
