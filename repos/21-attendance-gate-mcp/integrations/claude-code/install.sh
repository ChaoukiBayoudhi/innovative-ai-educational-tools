#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
pip install -e "$ROOT.[mcp]"
claude mcp add attendance-gate-mcp -- python3 -m attendance_gate_mcp.server
mkdir -p "$HOME/.claude/skills/attendance-gate-mcp"
cp "$ROOT/skill/SKILL.md" "$HOME/.claude/skills/attendance-gate-mcp/SKILL.md"
echo "Installed attendance-gate-mcp for Claude Code."
