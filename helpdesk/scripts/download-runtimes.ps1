$ErrorActionPreference = 'Stop'
$appRoot = Split-Path -Parent $PSScriptRoot
$runtimeRoot = Join-Path $appRoot '.runtime'
$downloadRoot = Join-Path $runtimeRoot 'downloads'
New-Item -ItemType Directory -Force $downloadRoot | Out-Null
$items = @(
    @{Name='node-v24.22.2-win-x64.zip'; Url='https://nodejs.org/dist/v24.22.2/node-v24.22.2-win-x64.zip'},
    @{Name='node-SHASUMS256.txt'; Url='https://nodejs.org/dist/v24.22.2/SHASUMS256.txt'},
    @{Name='mysql-8.4.13-winx64.zip'; Url='https://cdn.mysql.com/Downloads/MySQL-8.4/mysql-8.4.13-winx64.zip'}
)
foreach ($item in $items) {
    $target = Join-Path $downloadRoot $item.Name
    if (-not (Test-Path -LiteralPath $target)) {
        & curl.exe -fSL --retry 2 --connect-timeout 20 $item.Url -o $target
        if ($LASTEXITCODE -ne 0) { throw "Download failed: $($item.Name)" }
    }
}
$nodeZip = Join-Path $downloadRoot 'node-v24.22.2-win-x64.zip'
$actualNode = (Get-FileHash -LiteralPath $nodeZip -Algorithm SHA256).Hash.ToLower()
$sumLine = Get-Content (Join-Path $downloadRoot 'node-SHASUMS256.txt') | Where-Object { $_ -match '  node-v24.22.2-win-x64.zip$' }
if (-not $sumLine -or $actualNode -ne ($sumLine -split '\s+')[0]) { throw 'Node SHA256 mismatch' }
$mysqlZip = Join-Path $downloadRoot 'mysql-8.4.13-winx64.zip'
if ((Get-FileHash -LiteralPath $mysqlZip -Algorithm MD5).Hash.ToLower() -ne '7b94489d5524dea9b27097068bea25a8') { throw 'MySQL vendor MD5 mismatch' }
foreach ($archive in @($nodeZip, $mysqlZip)) {
    $targetDir = Join-Path $runtimeRoot ([IO.Path]::GetFileNameWithoutExtension($archive))
    if (-not (Test-Path -LiteralPath $targetDir)) { Expand-Archive -LiteralPath $archive -DestinationPath $runtimeRoot }
}
$manifest = foreach ($item in $items) {
    $path = Join-Path $downloadRoot $item.Name
    [ordered]@{ file=$item.Name; url=$item.Url; bytes=(Get-Item $path).Length; sha256=(Get-FileHash $path -Algorithm SHA256).Hash.ToLower() }
}
$manifest | ConvertTo-Json -Depth 4 | Set-Content -Encoding utf8 (Join-Path $appRoot 'evidence/2026-11-05/P0-02/runtime-downloads.json')
Write-Output 'Portable Node/MySQL extracted; checksums verified.'
