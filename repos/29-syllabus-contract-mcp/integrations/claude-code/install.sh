#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
pip install -e "$ROOT.[mcp]"
claude mcp add syllabus-contract-mcp -- python3 -m syllabus_contract_mcp.server
mkdir -p "$HOME/.claude/skills/syllabus-contract-mcp"
cp "$ROOT/skill/SKILL.md" "$HOME/.claude/skills/syllabus-contract-mcp/SKILL.md"
echo "Installed syllabus-contract-mcp for Claude Code."
