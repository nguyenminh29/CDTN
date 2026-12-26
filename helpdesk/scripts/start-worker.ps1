param([Parameter(Mandatory = $true)][string]$ConfigFile)
$ErrorActionPreference = 'Stop'
$appRoot = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
. (Join-Path $PSScriptRoot 'use-project-storage.ps1') | Out-Null
$configPath = if ([IO.Path]::IsPathRooted($ConfigFile)) { [IO.Path]::GetFullPath($ConfigFile) } else { [IO.Path]::GetFullPath((Join-Path $appRoot $ConfigFile)) }
$localRoot = Join-Path $appRoot '.local'
if (-not $configPath.StartsWith($localRoot + '\', [StringComparison]::OrdinalIgnoreCase)) { throw 'Worker requires an explicit local runtime config.' }
$config = Get-Content -Raw -Encoding UTF8 -LiteralPath $configPath | ConvertFrom-Json
if ($config.schema_name -notmatch '^helpdesk_p5_test_[a-f0-9]{12}$') { throw 'P5-01 worker requires an explicit test schema.' }
$runtimeDir = if ([IO.Path]::IsPathRooted($config.runtime_dir)) { [IO.Path]::GetFullPath($config.runtime_dir) } else { [IO.Path]::GetFullPath((Join-Path $appRoot $config.runtime_dir)) }
if (-not $runtimeDir.StartsWith($localRoot + '\', [StringComparison]::OrdinalIgnoreCase)) { throw 'Worker runtime must be under project .local on D.' }
foreach ($path in @($appRoot, $configPath, $runtimeDir)) {
    $ancestor = $path
    while (-not (Test-Path -LiteralPath $ancestor)) { $ancestor = Split-Path -Parent $ancestor }
    $item = Get-Item -LiteralPath $ancestor -Force
    while ($null -ne $item) {
        if (($item.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0) { throw 'Worker paths cannot traverse a reparse point.' }
        if ($item -is [IO.FileInfo]) { $item = $item.Directory } else { $item = $item.Parent }
    }
}
if ([IO.Path]::GetPathRoot($appRoot) -ine 'D:\') { throw 'Worker must run on drive D.' }
New-Item -ItemType Directory -Path $runtimeDir -Force | Out-Null
$stdout = Join-Path $runtimeDir 'worker.stdout.log'
$stderr = Join-Path $runtimeDir 'worker.stderr.log'
$launchFile = Join-Path $runtimeDir 'worker-launch.json'
foreach ($path in @($stdout, $stderr, $launchFile, (Join-Path $runtimeDir 'worker.pid'))) {
    if (Test-Path -LiteralPath $path) { throw 'Use a fresh worker runtime directory; existing runtime artifacts are retained.' }
}
$env:HF_HUB_OFFLINE = '1'
$env:TRANSFORMERS_OFFLINE = '1'
$env:HF_DATASETS_OFFLINE = '1'
$env:PYTHONIOENCODING = 'utf-8'
$env:PYTHONPATH = (Join-Path $appRoot 'backend') + [IO.Path]::PathSeparator + $env:PYTHONPATH
$python = Join-Path $appRoot '.venv/Scripts/python.exe'
$arguments = @('-m', 'app.worker.main', '--config', ('"' + $configPath + '"'))
$started = Start-Process -FilePath $python -ArgumentList $arguments -WorkingDirectory $appRoot -WindowStyle Hidden -RedirectStandardOutput $stdout -RedirectStandardError $stderr -PassThru
$launch = [ordered]@{pid=$started.Id; parent_pid=$PID; created_utc=$started.StartTime.ToUniversalTime().ToString('o'); config=$configPath; runtime_dir=$runtimeDir; executable=$python}
[IO.File]::WriteAllText($launchFile, ($launch | ConvertTo-Json), [Text.UTF8Encoding]::new($false))
Write-Output "Started test-schema worker process $($started.Id)."
