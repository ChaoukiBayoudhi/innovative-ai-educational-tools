#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
pip install -e "$ROOT.[mcp]"
claude mcp add deep-probe-mcp -- python3 -m deep_probe_mcp.server
mkdir -p "$HOME/.claude/skills/deep-probe-mcp"
cp "$ROOT/skill/SKILL.md" "$HOME/.claude/skills/deep-probe-mcp/SKILL.md"
echo "Installed deep-probe-mcp for Claude Code."
