$ErrorActionPreference = "Stop"
.\.venv\Scripts\Activate.ps1
pytest tests/ -v
