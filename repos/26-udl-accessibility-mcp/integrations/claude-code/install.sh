#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
pip install -e "$ROOT.[mcp]"
claude mcp add udl-accessibility-mcp -- python3 -m udl_accessibility_mcp.server
mkdir -p "$HOME/.claude/skills/udl-accessibility-mcp"
cp "$ROOT/skill/SKILL.md" "$HOME/.claude/skills/udl-accessibility-mcp/SKILL.md"
echo "Installed udl-accessibility-mcp for Claude Code."
