"""MCP server exposing lab-forge-mcp tools via FastMCP (stdio)."""

from __future__ import annotations

import json
import sys
from typing import Any

from .engine import audit_ai_resistance, generate_scaffold, run_mutation_audit


def _create_fastmcp_server() -> Any:
    try:
        from mcp.server.fastmcp import FastMCP  # type: ignore[import-not-found]
    except ImportError as exc:
        raise RuntimeError(
            "The 'mcp' package is required to run the MCP server. "
            "Install it with: pip install -e '.[mcp]' "
            "or use the zero-dependency CLI: lab-forge-cli"
        ) from exc

    mcp = FastMCP("lab-forge-mcp")

    @mcp.tool()
    def tool_generate_scaffold(solution_path: str, difficulty: str = "medium") -> str:
        """Generate starter code with calibrated TODO gaps from a reference Python solution."""
        return json.dumps(generate_scaffold(solution_path, difficulty=difficulty).to_dict(), indent=2)

    @mcp.tool()
    def tool_run_mutation_audit(
        solution_path: str, test_path: str, max_mutants: int = 20, timeout_sec: int = 5
    ) -> str:
        """Run misconception-targeted AST mutants against a unittest suite in an isolated temp sandbox."""
        return json.dumps(
            run_mutation_audit(solution_path, test_path, max_mutants=max_mutants, timeout_sec=timeout_sec).to_dict(),
            indent=2,
        )

    @mcp.tool()
    def tool_audit_ai_resistance(lab_prompt: str, solution_path: str | None = None) -> str:
        """Score a lab prompt for zero-shot AI copy-paste risk and suggest structural redesigns."""
        return json.dumps(audit_ai_resistance(lab_prompt, solution_path=solution_path).to_dict(), indent=2)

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
