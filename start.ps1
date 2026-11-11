$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$TmpDir = Join-Path $Root "backend\data\tmp"
New-Item -ItemType Directory -Force -Path $TmpDir | Out-Null

$env:TMP = $TmpDir
$env:TEMP = $TmpDir
$env:PYTHONPATH = Join-Path $Root "backend"

Write-Host "Starting 收料门 · SpecGate at http://127.0.0.1:8020 ..."
& (Join-Path $Root ".venv\Scripts\python.exe") -m uvicorn app.main:app --host 127.0.0.1 --port 8020
