#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
pip install -e "$ROOT.[mcp]"
claude mcp add rubric-calibrator-mcp -- python3 -m rubric_calibrator_mcp.server
mkdir -p "$HOME/.claude/skills/rubric-calibrator-mcp"
cp "$ROOT/skill/SKILL.md" "$HOME/.claude/skills/rubric-calibrator-mcp/SKILL.md"
echo "Installed rubric-calibrator-mcp for Claude Code."
