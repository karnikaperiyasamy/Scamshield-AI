# Single-command launcher for ScamShield AI (serves both Backend API and built React Frontend on one URL)
$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$BackendDir = Join-Path $RepoRoot "backend"
$FrontendDist = Join-Path $RepoRoot "frontend\dist\index.html"

if (-not (Test-Path $FrontendDist)) {
    Write-Host "Building React frontend bundle first..." -ForegroundColor Cyan
    Push-Location (Join-Path $RepoRoot "frontend")
    npm run build
    Pop-Location
}

Set-Location $BackendDir
Write-Host "Applying PostgreSQL migrations..." -ForegroundColor Cyan
.\.venv\Scripts\alembic.exe upgrade head

$Port = 8010
$Url = "http://127.0.0.1:$Port"
Write-Host "Starting ScamShield AI on $Url (open this link in Chrome)..." -ForegroundColor Green
Start-Process $Url
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port $Port
