#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
pip install -e "$ROOT.[mcp]"
claude mcp add bilingual-parity-mcp -- python3 -m bilingual_parity_mcp.server
mkdir -p "$HOME/.claude/skills/bilingual-parity-mcp"
cp "$ROOT/skill/SKILL.md" "$HOME/.claude/skills/bilingual-parity-mcp/SKILL.md"
echo "Installed bilingual-parity-mcp for Claude Code."
