$ErrorActionPreference = 'Stop'
$appRoot = Split-Path -Parent $PSScriptRoot
$server = Join-Path $appRoot '.runtime/mysql-8.4.13-winx64/bin/mysqld.exe'
$ini = Join-Path $appRoot '.local/my.ini'
$initSql = Join-Path $appRoot '.local/mysql-init.sql'
if (-not (Test-Path -LiteralPath $ini)) { throw 'Prepare local DB configuration first.' }
$listener = Get-NetTCPConnection -State Listen -LocalPort 3307 -ErrorAction SilentlyContinue
if ($listener) { throw 'Port 3307 already has a listener; verify it before starting.' }
$arguments = @('"--defaults-file=' + $ini + '"')
if (Test-Path -LiteralPath $initSql) { $arguments += '"--init-file=' + $initSql + '"' }
$dbProcess = Start-Process -FilePath $server -ArgumentList $arguments -WindowStyle Hidden -PassThru
$dbProcess.Id | Set-Content (Join-Path $appRoot '.local/mysql-process-id')
Write-Output "Started project MySQL process $($dbProcess.Id) on loopback port 3307."
