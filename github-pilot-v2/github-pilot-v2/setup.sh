#!/usr/bin/env bash
# GitHub Pilot — MCP Setup Script
# Configures the GitHub MCP server in ~/.gemini/settings.json
# and installs the skill.
#
# Usage:
#   bash setup.sh                    # interactive, prompts for PAT
#   bash setup.sh --token ghp_xxx    # non-interactive
#   bash setup.sh --remote           # use hosted MCP (no Docker needed)
#   bash setup.sh --scope workspace  # install skill to project only

set -e

# ── Colors ────────────────────────────────────────────────────────────────────
RED='\033[0;31m'; GREEN='\033[0;32m'; YELLOW='\033[1;33m'
BLUE='\033[0;34m'; NC='\033[0m'

# ── Defaults ──────────────────────────────────────────────────────────────────
SKILL_NAME="github-pilot"
SCOPE="user"
USE_REMOTE=false
PAT=""

# ── Parse args ────────────────────────────────────────────────────────────────
while [[ $# -gt 0 ]]; do
    case "$1" in
        --token)    PAT="$2"; shift 2 ;;
        --remote)   USE_REMOTE=true; shift ;;
        --scope)    SCOPE="$2"; shift 2 ;;
        *) echo "Unknown option: $1"; exit 1 ;;
    esac
done

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo ""
echo -e "${BLUE}╔══════════════════════════════════╗${NC}"
echo -e "${BLUE}║     GitHub Pilot — Setup         ║${NC}"
echo -e "${BLUE}╚══════════════════════════════════╝${NC}"
echo ""

# ── Step 1: Check prerequisites ───────────────────────────────────────────────
echo -e "${YELLOW}[1/4] Checking prerequisites...${NC}"

if ! command -v gemini &>/dev/null; then
    echo -e "${RED}✗ Gemini CLI not found. Install it first.${NC}"
    exit 1
fi
echo -e "${GREEN}  ✓ Gemini CLI found${NC}"

if [[ "$USE_REMOTE" == false ]]; then
    if ! command -v docker &>/dev/null; then
        echo -e "${YELLOW}  ⚠ Docker not found. Switching to remote MCP mode.${NC}"
        USE_REMOTE=true
    else
        if ! docker info &>/dev/null; then
            echo -e "${YELLOW}  ⚠ Docker is not running. Switching to remote MCP mode.${NC}"
            USE_REMOTE=true
        else
            echo -e "${GREEN}  ✓ Docker is running${NC}"
        fi
    fi
fi

if [[ "$USE_REMOTE" == true ]]; then
    echo -e "${BLUE}  → Using hosted GitHub MCP server (no Docker needed)${NC}"
fi

# ── Step 2: Get GitHub PAT ────────────────────────────────────────────────────
echo ""
echo -e "${YELLOW}[2/4] GitHub Personal Access Token...${NC}"

if [[ -z "$PAT" ]]; then
    # Check if already in environment
    if [[ -n "$GITHUB_MCP_PAT" ]]; then
        PAT="$GITHUB_MCP_PAT"
        echo -e "${GREEN}  ✓ Found GITHUB_MCP_PAT in environment${NC}"
    elif [[ -n "$GITHUB_PERSONAL_ACCESS_TOKEN" ]]; then
        PAT="$GITHUB_PERSONAL_ACCESS_TOKEN"
        echo -e "${GREEN}  ✓ Found GITHUB_PERSONAL_ACCESS_TOKEN in environment${NC}"
    else
        echo ""
        echo "  Create a PAT at: https://github.com/settings/personal-access-tokens/new"
        echo "  Required scopes: repo, read:user"
        echo ""
        read -rsp "  Enter your GitHub PAT: " PAT
        echo ""
        if [[ -z "$PAT" ]]; then
            echo -e "${RED}✗ No PAT provided. Exiting.${NC}"
            exit 1
        fi
    fi
fi

# Store PAT securely in ~/.gemini/.env
GEMINI_ENV="$HOME/.gemini/.env"
mkdir -p "$HOME/.gemini"

# Check if already exists to avoid duplicates
if grep -q "GITHUB_MCP_PAT" "$GEMINI_ENV" 2>/dev/null; then
    # Update existing
    if [[ "$OSTYPE" == "darwin"* ]]; then
        sed -i '' "s|^GITHUB_MCP_PAT=.*|GITHUB_MCP_PAT=$PAT|" "$GEMINI_ENV"
    else
        sed -i "s|^GITHUB_MCP_PAT=.*|GITHUB_MCP_PAT=$PAT|" "$GEMINI_ENV"
    fi
    echo -e "${GREEN}  ✓ Updated GITHUB_MCP_PAT in $GEMINI_ENV${NC}"
else
    echo "GITHUB_MCP_PAT=$PAT" >> "$GEMINI_ENV"
    echo -e "${GREEN}  ✓ Saved GITHUB_MCP_PAT to $GEMINI_ENV${NC}"
fi
chmod 600 "$GEMINI_ENV"

# ── Step 3: Configure MCP server in settings.json ────────────────────────────
echo ""
echo -e "${YELLOW}[3/4] Configuring GitHub MCP server...${NC}"

SETTINGS_FILE="$HOME/.gemini/settings.json"

# Create settings.json if it doesn't exist
if [[ ! -f "$SETTINGS_FILE" ]]; then
    echo '{}' > "$SETTINGS_FILE"
fi

# Use Python to safely merge the MCP config (handles existing settings)
python3 - "$SETTINGS_FILE" "$USE_REMOTE" <<'PYEOF'
import json, sys

settings_path = sys.argv[1]
use_remote = sys.argv[2].lower() == "true"

with open(settings_path, "r") as f:
    try:
        settings = json.load(f)
    except json.JSONDecodeError:
        settings = {}

if "mcpServers" not in settings:
    settings["mcpServers"] = {}

if use_remote:
    settings["mcpServers"]["github"] = {
        "httpUrl": "https://api.githubcopilot.com/mcp/",
        "headers": {
            "Authorization": "Bearer $GITHUB_MCP_PAT"
        }
    }
else:
    settings["mcpServers"]["github"] = {
        "command": "docker",
        "args": [
            "run", "-i", "--rm",
            "-e", "GITHUB_PERSONAL_ACCESS_TOKEN",
            "ghcr.io/github/github-mcp-server"
        ],
        "env": {
            "GITHUB_PERSONAL_ACCESS_TOKEN": "$GITHUB_MCP_PAT"
        }
    }

with open(settings_path, "w") as f:
    json.dump(settings, f, indent=2)

print(f"  settings.json updated: {settings_path}")
PYEOF

echo -e "${GREEN}  ✓ MCP server configured in $SETTINGS_FILE${NC}"

# ── Step 4: Install the skill ─────────────────────────────────────────────────
echo ""
echo -e "${YELLOW}[4/4] Installing github-pilot skill...${NC}"

if [[ "$SCOPE" == "workspace" ]]; then
    TARGET_DIR=".gemini/skills/$SKILL_NAME"
else
    TARGET_DIR="$HOME/.gemini/skills/$SKILL_NAME"
fi

# Guard: abort if source and destination are the same
if [[ "$(realpath "$SCRIPT_DIR" 2>/dev/null)" == "$(realpath "$TARGET_DIR" 2>/dev/null)" ]]; then
    echo -e "${YELLOW}  ⚠ Already installed at $TARGET_DIR — skipping copy${NC}"
else
    mkdir -p "$TARGET_DIR/scripts"
    cp "$SCRIPT_DIR/SKILL.md" "$TARGET_DIR/SKILL.md"
    if [[ -f "$SCRIPT_DIR/MCP_REFERENCE.md" ]]; then
        cp "$SCRIPT_DIR/MCP_REFERENCE.md" "$TARGET_DIR/MCP_REFERENCE.md"
    fi
    echo -e "${GREEN}  ✓ Skill installed to $TARGET_DIR${NC}"
fi

# ── Create commits output directory ──────────────────────────────────────────
mkdir -p "$HOME/Documents/commits"
echo -e "${GREEN}  ✓ Created ~/Documents/commits/ for history exports${NC}"

# ── Done ──────────────────────────────────────────────────────────────────────
echo ""
echo -e "${GREEN}╔══════════════════════════════════════════════════╗${NC}"
echo -e "${GREEN}║  ✅ GitHub Pilot is ready!                       ║${NC}"
echo -e "${GREEN}╚══════════════════════════════════════════════════╝${NC}"
echo ""
echo "  Next steps:"
echo "  1. Restart Gemini CLI"
echo "  2. Run: /mcp  (confirm 'github' shows as connected)"
echo "  3. Run: /skills list  (confirm 'github-pilot' is listed)"
echo ""
echo "  Try it:"
echo "    'push my changes with a good commit message'"
echo "    'create a github repo for this project'"
echo "    'save my commit history to a file'"
echo ""

if [[ "$USE_REMOTE" == false ]]; then
    echo -e "  ${YELLOW}Note: Docker must be running when you use this skill.${NC}"
    echo -e "  ${YELLOW}Pull the image now: docker pull ghcr.io/github/github-mcp-server${NC}"
    echo ""
fi
