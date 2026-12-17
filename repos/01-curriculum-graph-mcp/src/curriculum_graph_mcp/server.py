"""MCP server exposing curriculum-graph-mcp tools via FastMCP (stdio)."""

from __future__ import annotations

import json
import sys
from typing import Any

from .engine import (
    build_curriculum_graph,
    check_prerequisites,
    detect_forward_references,
    detect_orphan_and_drift,
    export_graph,
    get_concept_timeline,
    summarize_graph,
)


def _create_fastmcp_server() -> Any:
    try:
        from mcp.server.fastmcp import FastMCP  # type: ignore[import-not-found]
    except ImportError as exc:
        raise RuntimeError(
            "The 'mcp' package is required to run the MCP server. "
            "Install it with: pip install -e '.[mcp]' "
            "or use the zero-dependency CLI: curriculum-graph-cli"
        ) from exc

    mcp = FastMCP("curriculum-graph-mcp")

    @mcp.tool()
    def tool_build_curriculum_graph(course_dir: str, save_path: str | None = None) -> str:
        """Scan a course directory, build the concept prerequisite DAG, and return summary metrics."""
        graph = build_curriculum_graph(course_dir, save_path=save_path)
        return json.dumps(summarize_graph(graph), indent=2)

    @mcp.tool()
    def tool_check_prerequisites(
        course_dir: str, concept: str, target_chapter: int | None = None
    ) -> str:
        """Verify direct and transitive prerequisites for a concept before a target chapter."""
        graph = build_curriculum_graph(course_dir)
        return json.dumps(check_prerequisites(graph, concept, target_chapter), indent=2)

    @mcp.tool()
    def tool_detect_forward_references(course_dir: str) -> str:
        """List every concept, theorem, or label used before the chapter where it is introduced."""
        graph = build_curriculum_graph(course_dir)
        return json.dumps([i.to_dict() for i in detect_forward_references(graph)], indent=2)

    @mcp.tool()
    def tool_detect_orphan_and_drift(
        course_dir: str, removed_concepts: list[str] | None = None
    ) -> str:
        """Detect missing definitions, prerequisite cycles, orphans, and downstream revision drift."""
        graph = build_curriculum_graph(course_dir)
        return json.dumps(detect_orphan_and_drift(graph, removed_concepts), indent=2)

    @mcp.tool()
    def tool_get_concept_timeline(course_dir: str, concept: str | None = None) -> str:
        """Return introduced -> reinforced -> assessed timeline for one concept or all concepts."""
        graph = build_curriculum_graph(course_dir)
        return json.dumps(get_concept_timeline(graph, concept), indent=2)

    @mcp.tool()
    def tool_export_graph(course_dir: str, fmt: str = "mermaid") -> str:
        """Export the curriculum DAG as 'mermaid', 'dot', or 'json'."""
        graph = build_curriculum_graph(course_dir)
        return export_graph(graph, fmt)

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
