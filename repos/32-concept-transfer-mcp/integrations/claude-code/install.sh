#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
pip install -e "$ROOT.[mcp]"
claude mcp add concept-transfer-mcp -- python3 -m concept_transfer_mcp.server
mkdir -p "$HOME/.claude/skills/concept-transfer-mcp"
cp "$ROOT/skill/SKILL.md" "$HOME/.claude/skills/concept-transfer-mcp/SKILL.md"
echo "Installed concept-transfer-mcp for Claude Code."
