#!/usr/bin/env bash
# Usage: bash install.sh [--scope workspace]

set -e
SKILL_NAME="gitignore-generator"
SCOPE="${2:-user}"

if [[ "$1" == "--scope" ]]; then SCOPE="$2"; fi

if [[ "$SCOPE" == "workspace" ]]; then
    TARGET_DIR=".gemini/skills/$SKILL_NAME"
else
    TARGET_DIR="$HOME/.gemini/skills/$SKILL_NAME"
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

mkdir -p "$TARGET_DIR/scripts"
cp "$SCRIPT_DIR/SKILL.md"                    "$TARGET_DIR/SKILL.md"
cp "$SCRIPT_DIR/scripts/gather_context.py"   "$TARGET_DIR/scripts/gather_context.py"
chmod +x "$TARGET_DIR/scripts/gather_context.py"

echo "✅ Installed to $TARGET_DIR"
echo "Run: /skills reload  then  /skills list"
