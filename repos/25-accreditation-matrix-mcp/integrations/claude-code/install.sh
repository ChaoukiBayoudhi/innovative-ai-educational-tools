#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
pip install -e "$ROOT.[mcp]"
claude mcp add accreditation-matrix-mcp -- python3 -m accreditation_matrix_mcp.server
mkdir -p "$HOME/.claude/skills/accreditation-matrix-mcp"
cp "$ROOT/skill/SKILL.md" "$HOME/.claude/skills/accreditation-matrix-mcp/SKILL.md"
echo "Installed accreditation-matrix-mcp for Claude Code."
