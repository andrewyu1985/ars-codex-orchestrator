#!/bin/bash
# ARS Codex Orchestrator — installer for Linux/macOS
set -e

echo ""
echo "=== ARS Codex Orchestrator Installer ==="
echo ""

# 1. Check Node.js
if ! command -v node &>/dev/null; then
    echo "ERROR: Node.js not found. Install from https://nodejs.org"
    exit 1
fi
echo "✓ Node.js $(node --version)"

# 2. Check Python 3
if ! command -v python3 &>/dev/null; then
    echo "ERROR: Python 3 not found. Install from https://python.org"
    exit 1
fi
echo "✓ Python $(python3 --version)"

# 3. Install Codex CLI
if ! command -v codex &>/dev/null; then
    echo "Installing Codex CLI..."
    npm install -g @openai/codex
else
    echo "✓ Codex $(codex --version 2>/dev/null | head -1)"
fi

# 4. Login to Codex (if needed)
echo ""
echo "Checking Codex authentication..."
if ! codex exec --skip-git-repo-check --dangerously-bypass-approvals-and-sandbox \
     --output-last-message /tmp/ars_auth_check.txt "Reply: OK" 2>/dev/null | grep -q "OK"; then
    echo "Please log in to Codex:"
    codex login
fi

# 5. Install Python dependencies
echo ""
echo "Installing Python dependencies..."
pip3 install pyyaml --quiet

# 6. Install ARS Codex skill
echo ""
echo "Installing academic-research-suite skill..."
INSTALLER="$HOME/.codex/skills/.system/skill-installer/scripts/install-skill-from-github.py"
if [ -f "$INSTALLER" ]; then
    python3 "$INSTALLER" \
        --repo Imbad0202/academic-research-skills-codex \
        --ref main \
        --path skills/academic-research-suite \
        --method git
    echo "✓ academic-research-suite skill installed"
else
    echo "WARNING: Skill installer not found. Installing manually..."
    mkdir -p "$HOME/.codex/skills"
    cd /tmp && git clone --depth 1 https://github.com/Imbad0202/academic-research-skills-codex ars-codex-tmp
    cp -r ars-codex-tmp/skills/academic-research-suite "$HOME/.codex/skills/"
    rm -rf ars-codex-tmp
    echo "✓ academic-research-suite skill installed (manual)"
fi

# 7. Make ars.py executable
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
chmod +x "$SCRIPT_DIR/ars.py"

# 8. Optional: add to PATH
if ! grep -q "ars-codex-orchestrator" "$HOME/.bashrc" 2>/dev/null; then
    echo ""
    echo "Add to PATH? (y/N)"
    read -r ans
    if [[ "$ans" == "y" || "$ans" == "Y" ]]; then
        echo "export PATH=\"\$PATH:$SCRIPT_DIR\"" >> "$HOME/.bashrc"
        echo "✓ Added to ~/.bashrc"
    fi
fi

echo ""
echo "=== Installation complete ==="
echo ""
echo "Run your first pipeline:"
echo "  python3 $SCRIPT_DIR/ars.py \"Your research topic\""
echo ""
echo "Options:"
echo "  --entry 2    Start from Write stage (skip research)"
echo "  --entry 3    Start from Review stage (you have a manuscript)"
echo "  --auto       Skip all confirmation prompts"
echo "  --resume DIR Resume a previous run"
echo ""
