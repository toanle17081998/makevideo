$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..")
& ".\.venv\Scripts\python.exe" -m pytest -q
if ($LASTEXITCODE) { throw "Python tests failed" }
npm run build
if ($LASTEXITCODE) { throw "Build failed" }
npm test
if ($LASTEXITCODE) { throw "Animation tests failed" }
Write-Host "Automated checks passed. For live UI verification, start backend and run python -m scripts.e2e."
