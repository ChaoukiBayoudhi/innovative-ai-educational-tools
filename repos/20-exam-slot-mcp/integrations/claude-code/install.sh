#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
pip install -e "$ROOT.[mcp]"
claude mcp add exam-slot-mcp -- python3 -m exam_slot_mcp.server
mkdir -p "$HOME/.claude/skills/exam-slot-mcp"
cp "$ROOT/skill/SKILL.md" "$HOME/.claude/skills/exam-slot-mcp/SKILL.md"
echo "Installed exam-slot-mcp for Claude Code."
