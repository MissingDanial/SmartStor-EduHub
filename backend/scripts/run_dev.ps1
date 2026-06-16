# 开发模式启动 (Windows PowerShell)
$ErrorActionPreference = "Stop"

Set-Location (Split-Path -Parent $PSScriptRoot)

if (-not (Test-Path .venv)) {
    Write-Host "[run_dev] Creating venv..."
    python -m venv .venv
}

& .venv\Scripts\Activate.ps1

if (-not (python -c "import fastapi" 2>$null)) {
    Write-Host "[run_dev] Installing requirements..."
    pip install -q -r requirements.txt
}

$env:CDES_DEBUG = "true"
if (-not $env:CDES_HOST) { $env:CDES_HOST = "127.0.0.1" }
if (-not $env:CDES_PORT) { $env:CDES_PORT = "5000" }

Write-Host "[run_dev] Starting uvicorn on http://$($env:CDES_HOST):$($env:CDES_PORT)"
python -m uvicorn cdes.main:app --host $env:CDES_HOST --port $env:CDES_PORT --reload
