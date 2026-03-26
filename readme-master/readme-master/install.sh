#!/usr/bin/env bash
# README Master — Installer
# Usage: bash install.sh [--scope workspace|user]
# Default scope: user  (~/.gemini/skills/)

set -e

SKILL_NAME="readme-master"
SCOPE="${2:-user}"

if [[ "$1" == "--scope" ]]; then
    SCOPE="$2"
fi

if [[ "$SCOPE" == "workspace" ]]; then
    TARGET_DIR=".gemini/skills/$SKILL_NAME"
    echo "📁 Installing to workspace: $TARGET_DIR"
else
    TARGET_DIR="$HOME/.gemini/skills/$SKILL_NAME"
    echo "📁 Installing to user scope: $TARGET_DIR"
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Create target and copy files
mkdir -p "$TARGET_DIR/scripts"
cp "$SCRIPT_DIR/SKILL.md"              "$TARGET_DIR/SKILL.md"
cp "$SCRIPT_DIR/TEMPLATE_REFERENCE.md" "$TARGET_DIR/TEMPLATE_REFERENCE.md"
cp "$SCRIPT_DIR/scripts/gather_context.py" "$TARGET_DIR/scripts/gather_context.py"
chmod +x "$TARGET_DIR/scripts/gather_context.py"

echo ""
echo "✅ Installed! Next steps:"
echo ""
echo "  1. Restart Gemini CLI (or run: /skills reload)"
echo "  2. Verify it's listed:  /skills list"
echo "  3. In any project, just say: 'Generate a README for this project'"
echo ""
echo "Gemini will automatically activate the skill and run the context"
echo "gatherer before writing your README."
