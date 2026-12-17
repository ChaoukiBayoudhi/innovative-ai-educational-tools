"""MCP server exposing slide-pacing-mcp tools via FastMCP (stdio)."""

from __future__ import annotations

import json
import sys
from typing import Any

from .engine import analyze_deck, export_report


def _create_fastmcp_server() -> Any:
    try:
        from mcp.server.fastmcp import FastMCP  # type: ignore[import-not-found]
    except ImportError as exc:
        raise RuntimeError(
            "The 'mcp' package is required to run the MCP server. "
            "Install it with: pip install -e '.[mcp]' "
            "or use the zero-dependency CLI: slide-pacing-cli"
        ) from exc

    mcp = FastMCP("slide-pacing-mcp")

    @mcp.tool()
    def tool_analyze_deck_pacing(
        deck_path: str, target_minutes: float = 60.0, wpm: float = 130.0
    ) -> str:
        """Analyze a Beamer (.tex), Markdown (.md), or PPTX (.pptx) deck for cognitive load and pacing."""
        report = analyze_deck(deck_path, target_minutes=target_minutes, wpm=wpm)
        return json.dumps(report.to_dict(), indent=2)

    @mcp.tool()
    def tool_find_overload_zones(
        deck_path: str, target_minutes: float = 60.0, wpm: float = 130.0
    ) -> str:
        """List heavy/overload slides and consecutive drop-off zones in a deck."""
        report = analyze_deck(deck_path, target_minutes=target_minutes, wpm=wpm)
        return json.dumps(
            {
                "overload_slides": [s.to_dict() for s in report.slides if s.severity in {"heavy", "overload"}],
                "drop_off_zones": [z.to_dict() for z in report.drop_off_zones],
            },
            indent=2,
        )

    @mcp.tool()
    def tool_suggest_splits_and_checkpoints(
        deck_path: str, target_minutes: float = 60.0, wpm: float = 130.0
    ) -> str:
        """Return concrete slide-split hints and 2-minute active-learning checkpoint placements."""
        report = analyze_deck(deck_path, target_minutes=target_minutes, wpm=wpm)
        return json.dumps(
            {
                "split_suggestions": [sp.to_dict() for sp in report.split_suggestions],
                "checkpoint_suggestions": [cp.to_dict() for cp in report.checkpoint_suggestions],
            },
            indent=2,
        )

    @mcp.tool()
    def tool_export_pacing_report(
        deck_path: str, fmt: str = "markdown", target_minutes: float = 60.0, wpm: float = 130.0
    ) -> str:
        """Export the pacing and cognitive load report in 'markdown', 'json', or 'csv'."""
        report = analyze_deck(deck_path, target_minutes=target_minutes, wpm=wpm)
        return export_report(report, fmt)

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
