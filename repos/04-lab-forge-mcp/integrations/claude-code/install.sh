#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
pip install -e "$ROOT.[mcp]"
claude mcp add lab-forge-mcp -- python3 -m lab_forge_mcp.server
mkdir -p "$HOME/.claude/skills/lab-forge-mcp"
cp "$ROOT/skill/SKILL.md" "$HOME/.claude/skills/lab-forge-mcp/SKILL.md"
echo "Installed lab-forge-mcp for Claude Code."
