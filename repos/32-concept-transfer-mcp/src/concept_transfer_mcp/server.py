"""MCP server for concept-transfer-mcp (stdio + optional Streamable HTTP)."""

from __future__ import annotations

import json
import sys
from typing import Any

from .engine import generate_transfer_prompts, verify_transfer_answer


def _create_fastmcp_server() -> Any:
    try:
        from mcp.server.fastmcp import FastMCP  # type: ignore[import-not-found]
    except ImportError as exc:
        raise RuntimeError(
            "The 'mcp' package is required to run the MCP server. "
            "Install it with: pip install -e '.[mcp]' "
            "or use the zero-dependency CLI."
        ) from exc

    mcp = FastMCP("concept-transfer-mcp")

    @mcp.tool()
    def tool_generate_transfer_prompts(
        principle: str,
        domain_a: str,
        domain_b: str,
        entity_a: str = "the key structure",
        count: int = 4,
    ) -> str:
        """Call engine.generate_transfer_prompts"""
        return json.dumps(
            generate_transfer_prompts(principle, domain_a, domain_b, entity_a, count),
            indent=2,
            default=str,
        )

    @mcp.tool()
    def tool_verify_transfer_answer(
        answer: str,
        domain_a: str,
        domain_b: str,
        principle: str,
        min_chars: int = 40,
    ) -> str:
        """Call engine.verify_transfer_answer"""
        return json.dumps(
            verify_transfer_answer(answer, domain_a, domain_b, principle, min_chars),
            indent=2,
            default=str,
        )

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
