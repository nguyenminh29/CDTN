$ErrorActionPreference = 'Stop'
$taskRoot = Split-Path -Parent $PSScriptRoot
$taskSession = Join-Path $taskRoot '.local/showcase/session.json'
if (-not (Test-Path -LiteralPath $taskSession)) { Write-Output 'No demo session recorded.'; return }
$taskRecords = Get-Content -LiteralPath $taskSession -Raw | ConvertFrom-Json
foreach ($taskRecord in $taskRecords) {
    $taskProcess = Get-Process -Id $taskRecord.pid -ErrorAction SilentlyContinue
    if (-not $taskProcess) { continue }
    if (-not $taskProcess.StartTime -or
        $taskProcess.StartTime.ToUniversalTime().Ticks -ne ([datetime]$taskRecord.created).ToUniversalTime().Ticks -or
        $taskProcess.Path -ine $taskRecord.executable) {
        throw 'Demo process identity changed. This process was preserved.'
    }
    $taskAll = @(Get-CimInstance Win32_Process)
    $taskOwned = @($taskAll | Where-Object ProcessId -eq $taskRecord.pid)
    do {
        $taskAdded = @($taskAll | Where-Object { $_.ParentProcessId -in @($taskOwned.ProcessId) -and $_.ProcessId -notin @($taskOwned.ProcessId) })
        $taskOwned += $taskAdded
    } while ($taskAdded.Count -gt 0)
    foreach ($taskChild in @($taskOwned | Sort-Object CreationDate -Descending)) {
        $taskCurrent = Get-CimInstance Win32_Process -Filter ('ProcessId=' + $taskChild.ProcessId)
        if ($taskCurrent -and ($taskCurrent.CreationDate -ne $taskChild.CreationDate -or $taskCurrent.ExecutablePath -ne $taskChild.ExecutablePath)) {
            throw 'Demo child identity changed. This process was preserved.'
        }
        if ($taskCurrent) { Stop-Process -Id $taskCurrent.ProcessId -ErrorAction Stop }
    }
}
Write-Output 'Demo API and frontend stopped. Demo tickets are retained.'
