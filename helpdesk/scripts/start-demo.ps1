$ErrorActionPreference = 'Stop'
$taskRoot = Split-Path -Parent $PSScriptRoot
$taskLocal = Join-Path $taskRoot '.local/showcase'
$taskManifest = Join-Path $taskLocal 'manifest.json'
if (-not (Test-Path -LiteralPath $taskManifest)) {
    throw 'Prepare the demo first with scripts/data/prepare-showcase.py.'
}
$taskConfig = Get-Content -LiteralPath (Join-Path $taskLocal 'db.json') -Raw | ConvertFrom-Json
$taskOwner = Get-Content -LiteralPath (Join-Path $taskLocal 'ownership.json') -Raw | ConvertFrom-Json
if ($taskConfig.host -ne '127.0.0.1' -or $taskConfig.port -ne 3307 -or
    $taskConfig.database -notmatch '^helpdesk_p5_test_[a-f0-9]{12}$' -or
    $taskConfig.database -ne $taskOwner.schema -or $taskConfig.user -ne $taskOwner.user) {
    throw 'Demo configuration must match its separately owned database and account.'
}
. (Join-Path $PSScriptRoot 'use-project-storage.ps1') | Out-Null
$taskSession = Join-Path $taskLocal 'session.json'
if (Test-Path -LiteralPath $taskSession) {
    $taskPrevious = Get-Content -LiteralPath $taskSession -Raw | ConvertFrom-Json
    $taskAlive = @($taskPrevious | Where-Object {
        $taskProcess = Get-Process -Id $_.pid -ErrorAction SilentlyContinue
        $taskProcess -and $taskProcess.StartTime -and
            $taskProcess.Path -ieq $_.executable -and
            $taskProcess.StartTime.ToUniversalTime().Ticks -eq ([datetime]$_.created).ToUniversalTime().Ticks
    })
    if ($taskAlive.Count -gt 0) {
        Write-Output 'Demo already has running processes. Open http://127.0.0.1:5174 or run scripts/stop-demo.ps1 first.'
        return
    }
}
foreach ($taskPort in @(8002, 5174)) {
    if (Get-NetTCPConnection -State Listen -LocalPort $taskPort -ErrorAction SilentlyContinue) {
        throw "Demo port $taskPort is in use. Existing processes were preserved."
    }
}
$taskNode = Join-Path $taskRoot '.runtime/node-v24.22.2-win-x64/node.exe'
$taskPython = Join-Path $taskRoot '.venv/Scripts/python.exe'
$taskFrontend = Join-Path $taskLocal 'frontend.mjs'
$taskRootJs = $taskRoot.Replace('\', '/') | ConvertTo-Json -Compress
@"
import { pathToFileURL } from 'node:url';
import path from 'node:path';
const root = $taskRootJs;
const { createServer } = await import(pathToFileURL(path.join(root, 'frontend/node_modules/vite/dist/node/index.js')).href);
process.chdir(path.join(root, 'frontend'));
const server = await createServer({
  configFile: path.join(root, 'frontend/vite.config.mjs'),
  cacheDir: path.join(root, '.local/showcase/vite-cache'),
  server: { host: '127.0.0.1', port: 5174, strictPort: true }
});
await server.listen();
server.printUrls();
"@ | Set-Content -LiteralPath $taskFrontend -Encoding UTF8
$taskNames = @('HELPDESK_DB_CONFIG_FILE', 'HELPDESK_CORS_ORIGINS', 'VITE_API_BASE_URL', 'PYTHONDONTWRITEBYTECODE')
$taskSaved = @{}
foreach ($taskName in $taskNames) { $taskSaved[$taskName] = [Environment]::GetEnvironmentVariable($taskName, 'Process') }
$taskRecords = @()
try {
    $env:HELPDESK_DB_CONFIG_FILE = Join-Path $taskLocal 'db.json'
    $env:HELPDESK_CORS_ORIGINS = '["http://127.0.0.1:5174"]'
    $env:VITE_API_BASE_URL = 'http://127.0.0.1:8002'
    $env:PYTHONDONTWRITEBYTECODE = '1'
    $taskPythonArgs = @('-B', '-m', 'uvicorn', 'app.main:create_app', '--factory', '--app-dir', ('"' + (Join-Path $taskRoot 'backend') + '"'), '--host', '127.0.0.1', '--port', '8002')
    foreach ($taskLaunch in @(
        @{ label = 'api'; file = $taskPython; arguments = $taskPythonArgs },
        @{ label = 'frontend'; file = $taskNode; arguments = @('"' + $taskFrontend + '"') }
    )) {
        $taskProcess = Start-Process -FilePath $taskLaunch.file -ArgumentList $taskLaunch.arguments -WorkingDirectory $taskRoot -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $taskLocal ($taskLaunch.label+'.stdout.log')) -RedirectStandardError (Join-Path $taskLocal ($taskLaunch.label+'.stderr.log'))
        $taskRecords += @{ label = $taskLaunch.label; pid = $taskProcess.Id; created = $taskProcess.StartTime.ToUniversalTime().ToString('o'); executable = $taskLaunch.file }
        ConvertTo-Json -InputObject @($taskRecords) | Set-Content -LiteralPath $taskSession -Encoding UTF8
    }
    $taskReady = $false
    for ($taskAttempt = 0; $taskAttempt -lt 40; $taskAttempt++) {
        try {
            $taskApi = Invoke-WebRequest 'http://127.0.0.1:8002/health/ready' -UseBasicParsing -TimeoutSec 2
            $taskUi = Invoke-WebRequest 'http://127.0.0.1:5174' -UseBasicParsing -TimeoutSec 2
            if ($taskApi.StatusCode -eq 200 -and $taskUi.StatusCode -eq 200) { $taskReady = $true; break }
        } catch { Start-Sleep -Milliseconds 500 }
    }
    if (-not $taskReady) { throw 'Demo did not become ready. See .local/showcase/*.stderr.log.' }
    Write-Output 'Demo ready: http://127.0.0.1:5174'
    Write-Output 'Accounts and password are the existing local demo accounts. Stop with scripts/stop-demo.ps1.'
} catch {
    & (Join-Path $PSScriptRoot 'stop-demo.ps1')
    throw
} finally {
    foreach ($taskName in $taskNames) { [Environment]::SetEnvironmentVariable($taskName, $taskSaved[$taskName], 'Process') }
}
