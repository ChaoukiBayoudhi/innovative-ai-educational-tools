#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
pip install -e "$ROOT.[mcp]"
claude mcp add course-sync-mcp -- python3 -m course_sync_mcp.server
mkdir -p "$HOME/.claude/skills/course-sync-mcp"
cp "$ROOT/skill/SKILL.md" "$HOME/.claude/skills/course-sync-mcp/SKILL.md"
echo "Installed course-sync-mcp for Claude Code."
