#!/usr/bin/env bash
# Install this repo's skills for Claude Code on this machine: copies kit/crew/skills/<name> and <repo>/skills/<name>
# to ~/.claude/skills/<name>, and the crew personas (kit/crew/agents/*.md) to ~/.claude/agents.
# Usage: ./install-skills.sh [--force] [name ...]     no name = all. A skill already there is left alone unless --force.
# The system-map skill needs the wiki skill beside it; installing all gives both.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DEST="${CLAUDE_SKILLS_DIR:-$HOME/.claude/skills}"
FORCE=0; [ "${1:-}" = "--force" ] && { FORCE=1; shift; }
mkdir -p "$DEST"
EXTRA="$HERE/../../skills"   # skills kept at the repo top, outside the crew pack
ALL=0
if [ $# -eq 0 ]; then ALL=1; set -- $(ls "$HERE/skills"; [ -d "$EXTRA" ] && ls "$EXTRA"); fi
for name in "$@"; do
  src="$HERE/skills/$name"; [ -d "$src" ] || src="$EXTRA/$name"
  [ -f "$src/SKILL.md" ] || { echo "no such skill: $name" >&2; exit 2; }
  if [ -e "$DEST/$name" ] && [ "$FORCE" -eq 0 ]; then echo "  already: $name (use --force to replace)"; continue; fi
  rm -rf "$DEST/$name.new"
  cp -r "$src" "$DEST/$name.new"
  find "$DEST/$name.new" -name __pycache__ -prune -exec rm -rf {} +
  rm -rf "$DEST/$name"
  mv "$DEST/$name.new" "$DEST/$name"
  echo "  installed: $name"
done
if [ "$ALL" -eq 1 ]; then
  ADEST="${CLAUDE_AGENTS_DIR:-$(dirname "$DEST")/agents}"; mkdir -p "$ADEST"
  for a in "$HERE"/agents/*.md; do
    n="$(basename "$a")"
    if [ -e "$ADEST/$n" ] && [ "$FORCE" -eq 0 ]; then echo "  already: agent $n"; continue; fi
    cp "$a" "$ADEST/$n"; echo "  installed: agent $n"
  done
fi
echo "done: skills in $DEST (start a new Claude Code session to load them)"
