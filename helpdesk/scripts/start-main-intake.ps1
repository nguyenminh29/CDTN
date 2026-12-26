param([switch]$Rehearsal)
$ErrorActionPreference = 'Stop'
$appRoot = [System.IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
if (-not $Rehearsal) {
    throw 'Main cutover is not accepted. Use -Rehearsal for the isolated copy on 5175.'
}
. (Join-Path $PSScriptRoot 'use-project-storage.ps1') | Out-Null
$runner = Join-Path $appRoot 'evidence/2026-12-02/INTAKE-PROMOTION-REHEARSAL-20261202-01/runtime.py'
$python = Join-Path $appRoot '.venv/Scripts/python.exe'
& $python -B $runner db-start
if ($LASTEXITCODE -ne 0) { throw 'Rehearsal DB startup failed; inspect private runtime logs.' }
try {
    & $python -B $runner apps-start
    if ($LASTEXITCODE -ne 0) { throw 'Rehearsal application startup failed; inspect private runtime logs.' }
} catch {
    & $python -B $runner stop
    throw
}
Write-Host 'Rehearsal: http://127.0.0.1:5175 - main 5173 and trial 5174 are unchanged.'
