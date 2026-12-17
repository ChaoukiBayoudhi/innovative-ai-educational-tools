#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
pip install -e "$ROOT.[mcp]"
claude mcp add slide-pacing-mcp -- python3 -m slide_pacing_mcp.server
mkdir -p "$HOME/.claude/skills/slide-pacing-mcp"
cp "$ROOT/skill/SKILL.md" "$HOME/.claude/skills/slide-pacing-mcp/SKILL.md"
echo "Installed slide-pacing-mcp for Claude Code."
