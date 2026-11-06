param([switch]$HostChecks)
$ErrorActionPreference = 'Stop'
$projectRoot = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../../../..'))
$capturedAt = [DateTimeOffset]::UtcNow.ToOffset([TimeSpan]::FromHours(7)).ToString('o')
function Probe($action) {
    try { @{ status = 'OK'; value = @(& $action) } }
    catch { @{ status = 'UNAVAILABLE'; error = $_.Exception.Message } }
}
if ($HostChecks) {
    $result = [ordered]@{
        captured_at = $capturedAt
        mode = 'read-only host metadata; no service/database changes'
        service = Probe { Get-Service MySQL80 | Select-Object Name,@{n='Status';e={$_.Status.ToString()}} }
        computer = Probe { Get-CimInstance Win32_ComputerSystem | Select-Object Manufacturer,Model,TotalPhysicalMemory,NumberOfLogicalProcessors }
        os = Probe { Get-CimInstance Win32_OperatingSystem | Select-Object Caption,Version,OSArchitecture }
        mysql_listeners = Probe { Get-NetTCPConnection -State Listen | Where-Object { $_.LocalPort -in 3306,33060,3307 } | Select-Object LocalAddress,LocalPort,OwningProcess }
        mysql_schema_directories = Probe { Get-ChildItem -LiteralPath 'C:/ProgramData/MySQL/MySQL Server 8.0/Data' -Directory -Force | Select-Object -ExpandProperty Name }
    }
    $outputName = 'host-observation.json'
} else {
    $scanRoots = @($projectRoot,'D:/cđtn','C:/Users/AD/source/repos','C:/Users/AD/Documents/Codex')
    $excluded = @('!**/.git/**','!**/.venv/**','!**/venv/**','!**/node_modules/**','!**/__pycache__/**','!**/model/**','!**/tmp/**')
    $searches = foreach ($scanRoot in $scanRoots) {
        $rgArgs = @('--files','--hidden')
        foreach ($pattern in $excluded) { $rgArgs += @('-g',$pattern) }
        $files = @(& rg @rgArgs $scanRoot)
        $exitCode = $LASTEXITCODE
        [ordered]@{
            root = $scanRoot
            rg_exit_code = $exitCode
            # rg exit 1 means no files, not a successful match.
            files = $files
            application_markers = @($files | Where-Object { $_ -match '(?i)(^|[\\/])(package\.json|alembic\.ini|pyproject\.toml|\.env(\..*)?|compose\.ya?ml|docker-compose\.ya?ml)$|\.(sql|db|sqlite3?)$' })
        }
    }
    $nameArgs = @('--files','--hidden')
    foreach ($pattern in $excluded) { $nameArgs += @('-g',$pattern) }
    foreach ($pattern in @('AGENTS.md','*[Hh]elpdesk*','*[Hh]elp[Dd]esk*','*[Hh]elp-desk*','*[Hh]elp_[Dd]esk*','*ITSM*','*[Tt]icket*')) { $nameArgs += @('-g',$pattern) }
    $namedFiles = @(& rg @nameArgs 'D:/Học' 'D:/Ứng dụng Py' 'C:/Users/AD/Downloads' 'C:/Users/AD/Desktop')
    $namedExit = $LASTEXITCODE
    $toolsFound = @('python','py','node','npm','mysql','mysqld','mariadb','docker','git','rg') | ForEach-Object {
        $command = Get-Command $_ -ErrorAction SilentlyContinue
        [ordered]@{ name = $_; found = [bool]$command; source = $command.Source }
    }
    $mysqlBin = 'C:/Program Files/MySQL/MySQL Server 8.0/bin'
    $result = [ordered]@{
        captured_at = $capturedAt
        project_root = $projectRoot
        scope_note = 'Selected local project locations only; no remote repositories, cloud drives, archive contents or full-disk search.'
        excluded_globs = $excluded
        file_searches = @($searches)
        extra_filename_search = @{ roots=@('D:/Học','D:/Ứng dụng Py','C:/Users/AD/Downloads','C:/Users/AD/Desktop'); rg_exit_code=$namedExit; files=$namedFiles }
        tools_on_path = @($toolsFound)
        versions = @{
            sandbox_python = (& (Join-Path $projectRoot 'work/feasibility-20261017/.venv/Scripts/python.exe') --version)
            node = (& 'C:/Program Files/nodejs/node.exe' --version)
            mysql_client = (& "$mysqlBin/mysql.exe" --version)
            mysql_server_binary = (& "$mysqlBin/mysqld.exe" --version)
        }
        mysql_service_registration = Probe { Get-ItemProperty -LiteralPath 'HKLM:/SYSTEM/CurrentControlSet/Services/MySQL80' -Name DisplayName,ImagePath,Start | Select-Object DisplayName,ImagePath,Start }
        mysql_ini_allowlisted_settings = Probe { Select-String -LiteralPath 'C:/ProgramData/MySQL/MySQL Server 8.0/my.ini' -Pattern '^\s*(port|datadir|bind-address|mysqlx_port|default-storage-engine|character-set-server)\s*=' | ForEach-Object { $_.Line } }
        db_environment_variable_names_only = @(Get-ChildItem Env: | Where-Object { $_.Name -match '(?i)^(MYSQL|MARIADB|DATABASE|DB_)' } | Select-Object -ExpandProperty Name)
        login_file_presence_only = @(@('C:/Users/AD/.my.cnf','C:/Users/AD/.mylogin.cnf','C:/Users/AD/AppData/Roaming/MySQL/.mylogin.cnf') | ForEach-Object { @{path=$_;exists=(Test-Path -LiteralPath $_)} })
        mysql_logical_schema_audit = 'NOT_RUN: no Helpdesk connection/account/schema supplied; no credentials guessed, no SQL issued.'
    }
    $outputName = 'filesystem-observation.json'
}
$result | ConvertTo-Json -Depth 12 | Set-Content -LiteralPath (Join-Path $PSScriptRoot $outputName) -Encoding utf8
Write-Output "$outputName written ($capturedAt)"
