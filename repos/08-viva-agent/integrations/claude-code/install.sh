#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
pip install -e "$ROOT.[mcp]"
claude mcp add viva-agent -- python3 -m viva_agent.server
mkdir -p "$HOME/.claude/skills/viva-agent"
cp "$ROOT/skill/SKILL.md" "$HOME/.claude/skills/viva-agent/SKILL.md"
echo "Installed viva-agent for Claude Code."
