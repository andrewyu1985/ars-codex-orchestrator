# ARS Codex Orchestrator — installer for Windows (PowerShell)

Write-Host ""
Write-Host "=== ARS Codex Orchestrator Installer ===" -ForegroundColor Cyan
Write-Host ""

# 1. Check Node.js
if (-not (Get-Command node -ErrorAction SilentlyContinue)) {
    Write-Host "ERROR: Node.js not found. Install from https://nodejs.org" -ForegroundColor Red
    exit 1
}
Write-Host "✓ Node.js $(node --version)" -ForegroundColor Green

# 2. Check Python
$python = $null
foreach ($p in @("python", "python3", "py")) {
    if (Get-Command $p -ErrorAction SilentlyContinue) { $python = $p; break }
}
if (-not $python) {
    Write-Host "ERROR: Python not found. Install from https://python.org" -ForegroundColor Red
    exit 1
}
Write-Host "✓ Python $( & $python --version)" -ForegroundColor Green

# 3. Install / check Codex CLI
if (-not (Get-Command codex -ErrorAction SilentlyContinue)) {
    Write-Host "Installing Codex CLI..."
    npm install -g @openai/codex
} else {
    Write-Host "✓ Codex already installed" -ForegroundColor Green
}

# 4. Install Python dependencies
Write-Host ""
Write-Host "Installing Python dependencies..."
& $python -m pip install pyyaml --quiet

# 5. Install ARS Codex skill
Write-Host ""
Write-Host "Installing academic-research-suite skill..."
$installer = "$env:USERPROFILE\.codex\skills\.system\skill-installer\scripts\install-skill-from-github.py"
if (Test-Path $installer) {
    & $python $installer `
        --repo Imbad0202/academic-research-skills-codex `
        --ref main `
        --path skills/academic-research-suite `
        --method git
    Write-Host "✓ academic-research-suite skill installed" -ForegroundColor Green
} else {
    Write-Host "WARNING: Skill installer not found. Installing manually..." -ForegroundColor Yellow
    $skillsDir = "$env:USERPROFILE\.codex\skills"
    New-Item -ItemType Directory -Force -Path $skillsDir | Out-Null
    $tmpDir = "$env:TEMP\ars-codex-tmp"
    git clone --depth 1 https://github.com/Imbad0202/academic-research-skills-codex $tmpDir
    Copy-Item -Recurse -Force "$tmpDir\skills\academic-research-suite" $skillsDir
    Remove-Item -Recurse -Force $tmpDir
    Write-Host "✓ academic-research-suite skill installed (manual)" -ForegroundColor Green
}

Write-Host ""
Write-Host "=== Installation complete ===" -ForegroundColor Cyan
Write-Host ""
$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
Write-Host "Run your first pipeline:" -ForegroundColor Yellow
Write-Host "  $python $scriptDir\ars.py `"Your research topic`""
Write-Host ""
Write-Host "Options:"
Write-Host "  --entry 2    Start from Write stage"
Write-Host "  --entry 3    Start from Review stage"
Write-Host "  --auto       Skip all confirmation prompts"
Write-Host "  --resume DIR Resume a previous run"
Write-Host ""
