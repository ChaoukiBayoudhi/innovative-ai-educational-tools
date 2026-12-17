#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
pip install -e "$ROOT.[mcp]"
claude mcp add faded-example-mcp -- python3 -m faded_example_mcp.server
mkdir -p "$HOME/.claude/skills/faded-example-mcp"
cp "$ROOT/skill/SKILL.md" "$HOME/.claude/skills/faded-example-mcp/SKILL.md"
echo "Installed faded-example-mcp for Claude Code."
