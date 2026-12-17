#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
pip install -e "$ROOT.[mcp]"
claude mcp add peer-review-calib-mcp -- python3 -m peer_review_calib_mcp.server
mkdir -p "$HOME/.claude/skills/peer-review-calib-mcp"
cp "$ROOT/skill/SKILL.md" "$HOME/.claude/skills/peer-review-calib-mcp/SKILL.md"
echo "Installed peer-review-calib-mcp for Claude Code."
