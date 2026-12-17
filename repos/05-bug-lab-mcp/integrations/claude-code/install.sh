#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
pip install -e "$ROOT.[mcp]"
claude mcp add bug-lab-mcp -- python3 -m bug_lab_mcp.server
mkdir -p "$HOME/.claude/skills/bug-lab-mcp"
cp "$ROOT/skill/SKILL.md" "$HOME/.claude/skills/bug-lab-mcp/SKILL.md"
echo "Installed bug-lab-mcp for Claude Code."
