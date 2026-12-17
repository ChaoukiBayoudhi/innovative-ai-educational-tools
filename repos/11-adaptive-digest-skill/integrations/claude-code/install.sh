#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
pip install -e "$ROOT.[mcp]"
claude mcp add adaptive-digest-skill -- python3 -m adaptive_digest_skill.server
mkdir -p "$HOME/.claude/skills/adaptive-digest-skill"
cp "$ROOT/skill/SKILL.md" "$HOME/.claude/skills/adaptive-digest-skill/SKILL.md"
echo "Installed adaptive-digest-skill for Claude Code."
