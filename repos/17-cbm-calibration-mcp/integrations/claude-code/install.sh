#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
pip install -e "$ROOT.[mcp]"
claude mcp add cbm-calibration-mcp -- python3 -m cbm_calibration_mcp.server
mkdir -p "$HOME/.claude/skills/cbm-calibration-mcp"
cp "$ROOT/skill/SKILL.md" "$HOME/.claude/skills/cbm-calibration-mcp/SKILL.md"
echo "Installed cbm-calibration-mcp for Claude Code."
