$ErrorActionPreference = 'Stop'
$appRoot = Split-Path -Parent $PSScriptRoot
$server = Join-Path $appRoot '.runtime/mysql-8.4.13-winx64/bin/mysqld.exe'
$ini = Join-Path $appRoot '.local/my.ini'
$initSql = Join-Path $appRoot '.local/mysql-init.sql'
if (-not (Test-Path -LiteralPath $ini)) { throw 'Prepare local DB configuration first.' }

# Existing workspace data only: no includes, initialization or mirror paths.
function Assert-PhysicalProjectPath([string]$path) {
    $item = Get-Item -LiteralPath $path -Force
    while ($null -ne $item) {
        if (($item.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0) {
            throw 'Project MySQL paths must not traverse a reparse point.'
        }
        if ($item -is [IO.FileInfo]) { $item = $item.Directory } else { $item = $item.Parent }
    }
}
if ([IO.Path]::GetPathRoot($appRoot) -ine 'D:\') { throw 'Project MySQL must run from drive D.' }
Assert-PhysicalProjectPath $server
Assert-PhysicalProjectPath $ini
if (Test-Path -LiteralPath $initSql) { throw 'mysql-init.sql requires a separate approved initialization operation.' }
$options = @{}
foreach ($line in Get-Content -Encoding UTF8 -LiteralPath $ini) {
    $line = ([string]$line).Trim()
    if (-not $line -or $line.StartsWith('#') -or $line.StartsWith(';') -or $line -eq '[mysqld]') { continue }
    if ($line -notmatch '^([a-z0-9-]+)=(.+)$' -or $options.ContainsKey($Matches[1])) {
        throw 'Unexpected or duplicate local MySQL option.'
    }
    $options[$Matches[1]] = $Matches[2]
}
$expectedPaths = @{
    'basedir' = Join-Path $appRoot '.runtime/mysql-8.4.13-winx64'
    'datadir' = Join-Path $appRoot '.local/mysql-data'
    'log-error' = Join-Path $appRoot '.local/mysql-error.log'
    'pid-file' = Join-Path $appRoot '.local/mysql.pid'
}
$expectedValues = @{
    'bind-address' = '127.0.0.1'; 'port' = '3307'; 'mysqlx' = 'OFF'; 'skip-name-resolve' = 'ON'
    'character-set-server' = 'utf8mb4'; 'collation-server' = 'utf8mb4_0900_ai_ci'
    'default-time-zone' = '+00:00'; 'default-storage-engine' = 'InnoDB'; 'innodb-buffer-pool-size' = '128M'
}
if ($options.Count -ne $expectedPaths.Count + $expectedValues.Count) { throw 'Unapproved local MySQL option set.' }
foreach ($key in $expectedPaths.Keys) {
    if (-not $options.ContainsKey($key) -or [IO.Path]::GetFullPath($options[$key]) -ine [IO.Path]::GetFullPath($expectedPaths[$key])) {
        throw "Local MySQL $key must point to this workspace."
    }
    Assert-PhysicalProjectPath (Split-Path -Parent $expectedPaths[$key])
    if (Test-Path -LiteralPath $expectedPaths[$key]) { Assert-PhysicalProjectPath $expectedPaths[$key] }
}
foreach ($key in $expectedValues.Keys) {
    if (-not $options.ContainsKey($key) -or $options[$key] -cne $expectedValues[$key]) { throw "Unexpected local MySQL $key." }
}
$datadir = $expectedPaths['datadir']
if (-not (Test-Path -LiteralPath (Join-Path $datadir 'auto.cnf'))) { throw 'Existing initialized workspace datadir is required.' }
$listener = Get-NetTCPConnection -State Listen -LocalPort 3307 -ErrorAction SilentlyContinue
if ($listener) { throw 'Port 3307 already has a listener; verify it before starting.' }
$entries = @(Get-ChildItem -LiteralPath $datadir -Recurse -Force)
if (@($entries | Where-Object {($_.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0}).Count) { throw 'Datadir contains a reparse point.' }
$handles = New-Object 'System.Collections.Generic.List[System.IO.FileStream]'
try {
    foreach ($entry in $entries | Where-Object {-not $_.PSIsContainer}) {
        $handles.Add([IO.File]::Open($entry.FullName, [IO.FileMode]::Open, [IO.FileAccess]::Read, [IO.FileShare]::None))
    }
} finally {
    foreach ($handle in $handles) { $handle.Dispose() }
}
$arguments = @('"--defaults-file=' + $ini + '"')
$dbProcess = Start-Process -FilePath $server -ArgumentList $arguments -WindowStyle Hidden -PassThru
$dbProcess.Id | Set-Content (Join-Path $appRoot '.local/mysql-process-id')
Write-Output "Started project MySQL process $($dbProcess.Id) on loopback port 3307."
