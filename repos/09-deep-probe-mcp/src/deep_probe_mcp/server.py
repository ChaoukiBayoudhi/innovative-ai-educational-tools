from __future__ import annotations
import sys
import json, sys
from typing import Any
from .engine import compute_mastery_vector, generate_perturbations

def _create_fastmcp_server() -> Any:
    try:
        from mcp.server.fastmcp import FastMCP  # type: ignore[import-not-found]
    except ImportError as exc:
        raise RuntimeError("Install 'mcp' with: pip install -e '.[mcp]'") from exc
    mcp = FastMCP("deep-probe-mcp")

    @mcp.tool()
    def tool_generate_perturbations(concept: str, constraint: str = "bounded memory", assumption: str = "inputs are stationary") -> str:
        """Generate Bloom Analyze/Evaluate/Create perturbation prompts after a learner passes recall."""
        return json.dumps(generate_perturbations(concept, constraint, assumption), indent=2)

    @mcp.tool()
    def tool_compute_mastery_vector(records: list[dict[str, Any]]) -> str:
        """Compute 2D Surface Recall vs. Transfer Depth mastery vector per concept."""
        return json.dumps(compute_mastery_vector(records), indent=2)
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
