# Dot-source this before project commands. Changes apply only to this process
# and its children; no user/machine environment settings are modified.
$projectStorageRoot = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
$projectStorageAncestor = Get-Item -LiteralPath $projectStorageRoot -Force
while ($null -ne $projectStorageAncestor) {
    if ($projectStorageAncestor.LinkType -in @('Junction', 'SymbolicLink')) {
        $projectStorageTarget = @($projectStorageAncestor.Target)[0]
        if (-not [IO.Path]::IsPathRooted($projectStorageTarget)) {
            $projectStorageTarget = Join-Path $projectStorageAncestor.Parent.FullName $projectStorageTarget
        }
        $projectStorageSuffix = $projectStorageRoot.Substring($projectStorageAncestor.FullName.Length).TrimStart('\', '/')
        $projectStorageRoot = [IO.Path]::GetFullPath((Join-Path $projectStorageTarget $projectStorageSuffix))
        break
    }
    $projectStorageAncestor = $projectStorageAncestor.Parent
}

if ([IO.Path]::GetPathRoot($projectStorageRoot) -ine 'D:\') {
    throw 'Project storage must resolve to drive D. Check the project folder before continuing.'
}

$projectStorageTemp = Join-Path $projectStorageRoot '.local/tmp'
$projectStorageCache = Join-Path $projectStorageRoot '.local/cache'
$projectStorageVariables = [ordered]@{
    TEMP = $projectStorageTemp
    TMP = $projectStorageTemp
    TMPDIR = $projectStorageTemp
    PIP_CACHE_DIR = (Join-Path $projectStorageCache 'pip')
    NPM_CONFIG_CACHE = (Join-Path $projectStorageCache 'npm')
    HF_HOME = (Join-Path $projectStorageCache 'huggingface')
    HF_HUB_CACHE = (Join-Path $projectStorageCache 'huggingface/hub')
    TORCH_HOME = (Join-Path $projectStorageCache 'torch')
    XDG_CACHE_HOME = (Join-Path $projectStorageCache 'xdg')
    PYTHONPYCACHEPREFIX = (Join-Path $projectStorageCache 'pycache')
    UV_CACHE_DIR = (Join-Path $projectStorageCache 'uv')
    MPLCONFIGDIR = (Join-Path $projectStorageCache 'matplotlib')
}
foreach ($projectStorageEntry in $projectStorageVariables.GetEnumerator()) {
    New-Item -ItemType Directory -Force -Path $projectStorageEntry.Value | Out-Null
    [Environment]::SetEnvironmentVariable($projectStorageEntry.Key, $projectStorageEntry.Value, 'Process')
}

[PSCustomObject]@{
    AppRoot = $projectStorageRoot
    Temp = $projectStorageTemp
    Cache = $projectStorageCache
    EnvironmentScope = 'Process'
}
