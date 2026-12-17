#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
pip install -e "$ROOT.[mcp]"
claude mcp add exam-lens-mcp -- python3 -m exam_lens_mcp.server
mkdir -p "$HOME/.claude/skills/exam-lens-mcp"
cp "$ROOT/skill/SKILL.md" "$HOME/.claude/skills/exam-lens-mcp/SKILL.md"
echo "Installed exam-lens-mcp for Claude Code."
