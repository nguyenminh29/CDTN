param(
    [ValidateSet('plan', 'tools', 'configure')][string]$Action = 'plan',
    [string]$PythonExe,
    [string]$ArchiveDirectory,
    [switch]$InitializeNewInstance,
    [switch]$WithDemoTickets
)
$ErrorActionPreference = 'Stop'
if ($WithDemoTickets -and ($Action -ne 'configure' -or -not $InitializeNewInstance)) {
    throw 'WithDemoTickets requires -Action configure -InitializeNewInstance; no existing instance is seeded.'
}
$appRoot = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
if (-not $PythonExe) { $PythonExe = Join-Path $appRoot '.venv/Scripts/python.exe' }
if (-not (Test-Path -LiteralPath $PythonExe -PathType Leaf)) { throw 'Select an existing Python 3.12.14 x64 executable with -PythonExe.' }
$helper = Join-Path $PSScriptRoot 'setup_clone.py'
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:PYTHONIOENCODING = 'utf-8'
if ($Action -ne 'plan') {
    & $PythonExe -B $helper --action plan
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    . (Join-Path $PSScriptRoot 'use-project-storage.ps1') | Out-Null
}
$arguments = @('-B', $helper, '--action', $Action)
if ($ArchiveDirectory) { $arguments += @('--archive-directory', $ArchiveDirectory) }
if ($InitializeNewInstance) { $arguments += '--initialize-new-instance' }
if ($WithDemoTickets) { $arguments += '--with-demo-tickets' }
& $PythonExe @arguments
exit $LASTEXITCODE
