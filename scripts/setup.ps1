# TAS setup for Windows PowerShell 5.1+
$ErrorActionPreference = "Stop"
Write-Host "=== TAS Setup ===" -ForegroundColor Cyan

if (-not (Test-Path ".venv")) {
    python -m venv .venv
}
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

if (-not (Test-Path ".env")) {
    Copy-Item .env.example .env
    Write-Host "Created .env from .env.example"
}

Push-Location frontend
if (-not (Test-Path "node_modules")) {
    npm install
}
Pop-Location

Write-Host "Setup complete. Run scripts\run.ps1" -ForegroundColor Green
