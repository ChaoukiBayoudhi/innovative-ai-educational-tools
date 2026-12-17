#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
pip install -e "$ROOT.[mcp]"
claude mcp add parsons-trace-mcp -- python3 -m parsons_trace_mcp.server
mkdir -p "$HOME/.claude/skills/parsons-trace-mcp"
cp "$ROOT/skill/SKILL.md" "$HOME/.claude/skills/parsons-trace-mcp/SKILL.md"
echo "Installed parsons-trace-mcp for Claude Code."
