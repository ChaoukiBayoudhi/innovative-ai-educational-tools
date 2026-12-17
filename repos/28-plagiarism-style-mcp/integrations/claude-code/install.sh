#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
pip install -e "$ROOT.[mcp]"
claude mcp add plagiarism-style-mcp -- python3 -m plagiarism_style_mcp.server
mkdir -p "$HOME/.claude/skills/plagiarism-style-mcp"
cp "$ROOT/skill/SKILL.md" "$HOME/.claude/skills/plagiarism-style-mcp/SKILL.md"
echo "Installed plagiarism-style-mcp for Claude Code."
