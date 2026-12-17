#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
pip install -e "$ROOT.[mcp]"
claude mcp add mental-model-mcp -- python3 -m mental_model_mcp.server
mkdir -p "$HOME/.claude/skills/mental-model-mcp"
cp "$ROOT/skill/SKILL.md" "$HOME/.claude/skills/mental-model-mcp/SKILL.md"
echo "Installed mental-model-mcp for Claude Code."
