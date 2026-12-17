#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
pip install -e "$ROOT.[mcp]"
claude mcp add curriculum-graph-mcp -- python3 -m curriculum_graph_mcp.server
mkdir -p "$HOME/.claude/skills/curriculum-graph-mcp"
cp "$ROOT/skill/SKILL.md" "$HOME/.claude/skills/curriculum-graph-mcp/SKILL.md"
echo "Installed curriculum-graph-mcp for Claude Code."
