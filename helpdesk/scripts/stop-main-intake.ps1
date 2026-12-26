param([switch]$Rehearsal)
$ErrorActionPreference = 'Stop'
if (-not $Rehearsal) { throw 'Use -Rehearsal to stop only the owned D-50 rehearsal runtime.' }
$appRoot = [System.IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
. (Join-Path $PSScriptRoot 'use-project-storage.ps1') | Out-Null
& (Join-Path $appRoot '.venv/Scripts/python.exe') -B (Join-Path $appRoot 'evidence/2026-12-02/INTAKE-PROMOTION-REHEARSAL-20261202-01/runtime.py') stop
if ($LASTEXITCODE -ne 0) { throw 'Cleanup incomplete; inspect ownership before stopping any other process.' }
