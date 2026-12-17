#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
pip install -e "$ROOT.[mcp]"
claude mcp add exam-isomorph-mcp -- python3 -m exam_isomorph_mcp.server
mkdir -p "$HOME/.claude/skills/exam-isomorph-mcp"
cp "$ROOT/skill/SKILL.md" "$HOME/.claude/skills/exam-isomorph-mcp/SKILL.md"
echo "Installed exam-isomorph-mcp for Claude Code."
