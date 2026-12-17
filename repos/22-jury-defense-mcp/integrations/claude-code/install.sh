#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
pip install -e "$ROOT.[mcp]"
claude mcp add jury-defense-mcp -- python3 -m jury_defense_mcp.server
mkdir -p "$HOME/.claude/skills/jury-defense-mcp"
cp "$ROOT/skill/SKILL.md" "$HOME/.claude/skills/jury-defense-mcp/SKILL.md"
echo "Installed jury-defense-mcp for Claude Code."
