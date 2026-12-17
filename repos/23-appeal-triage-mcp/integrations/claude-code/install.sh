#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
pip install -e "$ROOT.[mcp]"
claude mcp add appeal-triage-mcp -- python3 -m appeal_triage_mcp.server
mkdir -p "$HOME/.claude/skills/appeal-triage-mcp"
cp "$ROOT/skill/SKILL.md" "$HOME/.claude/skills/appeal-triage-mcp/SKILL.md"
echo "Installed appeal-triage-mcp for Claude Code."
