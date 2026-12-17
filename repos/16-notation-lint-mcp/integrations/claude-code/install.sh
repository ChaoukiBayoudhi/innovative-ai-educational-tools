#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
pip install -e "$ROOT.[mcp]"
claude mcp add notation-lint-mcp -- python3 -m notation_lint_mcp.server
mkdir -p "$HOME/.claude/skills/notation-lint-mcp"
cp "$ROOT/skill/SKILL.md" "$HOME/.claude/skills/notation-lint-mcp/SKILL.md"
echo "Installed notation-lint-mcp for Claude Code."
