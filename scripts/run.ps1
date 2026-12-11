# Start TAS backend (frontend: cd frontend; npm run dev)
$ErrorActionPreference = "Stop"
.\.venv\Scripts\Activate.ps1
Write-Host "Starting API on http://localhost:8000" -ForegroundColor Cyan
uvicorn backend.main:app --reload --port 8000
