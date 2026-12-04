$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..")
if (-not (Test-Path ".venv")) {
    python -m venv .venv
    if ($LASTEXITCODE) { throw "Python environment creation failed" }
}
& ".\.venv\Scripts\python.exe" -m pip install -r requirements.txt
if ($LASTEXITCODE) { throw "Python dependency installation failed" }
npm ci
if ($LASTEXITCODE) { throw "Node dependency installation failed" }
& ".\.venv\Scripts\python.exe" -m playwright install chromium
if ($LASTEXITCODE) { throw "Chromium installation failed" }
npm run build
if ($LASTEXITCODE) { throw "Web build failed" }
Write-Host "Ready. Run .\.venv\Scripts\python -m backend, then open http://127.0.0.1:8765."
