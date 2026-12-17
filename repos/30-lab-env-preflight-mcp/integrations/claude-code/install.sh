#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
pip install -e "$ROOT.[mcp]"
claude mcp add lab-env-preflight-mcp -- python3 -m lab_env_preflight_mcp.server
mkdir -p "$HOME/.claude/skills/lab-env-preflight-mcp"
cp "$ROOT/skill/SKILL.md" "$HOME/.claude/skills/lab-env-preflight-mcp/SKILL.md"
echo "Installed lab-env-preflight-mcp for Claude Code."
