#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
pip install -e "$ROOT.[mcp]"
claude mcp add feedback-quality-mcp -- python3 -m feedback_quality_mcp.server
mkdir -p "$HOME/.claude/skills/feedback-quality-mcp"
cp "$ROOT/skill/SKILL.md" "$HOME/.claude/skills/feedback-quality-mcp/SKILL.md"
echo "Installed feedback-quality-mcp for Claude Code."
