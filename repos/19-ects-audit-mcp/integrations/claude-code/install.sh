#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
pip install -e "$ROOT.[mcp]"
claude mcp add ects-audit-mcp -- python3 -m ects_audit_mcp.server
mkdir -p "$HOME/.claude/skills/ects-audit-mcp"
cp "$ROOT/skill/SKILL.md" "$HOME/.claude/skills/ects-audit-mcp/SKILL.md"
echo "Installed ects-audit-mcp for Claude Code."
