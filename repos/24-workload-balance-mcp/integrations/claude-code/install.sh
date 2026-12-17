#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
pip install -e "$ROOT.[mcp]"
claude mcp add workload-balance-mcp -- python3 -m workload_balance_mcp.server
mkdir -p "$HOME/.claude/skills/workload-balance-mcp"
cp "$ROOT/skill/SKILL.md" "$HOME/.claude/skills/workload-balance-mcp/SKILL.md"
echo "Installed workload-balance-mcp for Claude Code."
