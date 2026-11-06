$ErrorActionPreference = 'Stop'
$appRoot = Split-Path -Parent $PSScriptRoot
& "$appRoot/.venv/Scripts/python.exe" -m uvicorn app.main:create_app --factory --app-dir "$appRoot/backend" --host 127.0.0.1 --port 8000
exit $LASTEXITCODE
