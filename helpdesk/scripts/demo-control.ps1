param(
    [Parameter(Mandatory = $true)][ValidateSet('start', 'stop', 'status', 'check')][string]$Action,
    [Parameter(Mandatory = $true)][ValidateSet('5173', '5174')][string]$Port,
    [switch]$NoBrowser
)
$ErrorActionPreference = 'Stop'
try {
    $appRoot = Split-Path -Parent $PSScriptRoot
    . (Join-Path $PSScriptRoot 'use-project-storage.ps1') | Out-Null
    $arguments = @('-B', (Join-Path $PSScriptRoot 'demo_launcher.py'), $Action, $Port)
    if ($NoBrowser) { $arguments += '--no-browser' }
    & (Join-Path $appRoot '.venv/Scripts/python.exe') @arguments
    exit $LASTEXITCODE
} catch {
    Write-Host 'Demo launcher could not run. Check the project path and local runtime.' -ForegroundColor Red
    exit 1
}
