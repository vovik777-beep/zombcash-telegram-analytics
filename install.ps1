$ErrorActionPreference = "Stop"
$Python = Get-Command py -ErrorAction SilentlyContinue
if ($Python) { py -3.12 -m venv .venv } else { python -m venv .venv }
if (-not (Test-Path ".venv\Scripts\python.exe")) { throw "Python 3.12/3.11 not found. Install Python and retry." }
& .\.venv\Scripts\python.exe -m pip install --upgrade pip
& .\.venv\Scripts\python.exe -m pip install -r requirements.txt
if (-not (Test-Path ".env")) { Copy-Item ".env.example" ".env" }
Write-Host "Installed. Edit .env with TG_API_ID and TG_API_HASH, then run .\collect.ps1" -ForegroundColor Green
