# Ham chung: goi script bash trong WSL Ubuntu tu thu muc du an (dot-source file nay)
$ErrorActionPreference = 'Stop'
$Distro = $env:DRONE_WSL_DISTRO
if (-not $Distro) { $Distro = [Environment]::GetEnvironmentVariable('DRONE_WSL_DISTRO', 'User') }
if (-not $Distro) {
    # Tu tim ban Ubuntu da cai (Ubuntu, Ubuntu-24.04, ...)
    $env:WSL_UTF8 = '1'
    $ds = @(& wsl.exe -l -q | ForEach-Object { $_.Trim([char]0, ' ') } | Where-Object { $_ -like 'Ubuntu*' })
    $Distro = if ($ds -contains 'Ubuntu-24.04') { 'Ubuntu-24.04' } elseif ($ds -contains 'Ubuntu') { 'Ubuntu' } elseif ($ds) { $ds[0] } else { 'Ubuntu' }
}
$RepoWin = Split-Path -Parent $PSScriptRoot

function Invoke-DroneWsl {
    param(
        [Parameter(Mandatory)] [string] $Script,
        [string[]] $Arguments = @(),
        [string] $EnvPrefix = ''
    )
    $repo = $RepoWin -replace '\\', '/'
    $wslRepo = (& wsl.exe -d $Distro -- wslpath -a "$repo" | Out-String).Trim()
    if (-not $wslRepo) { Write-Error "Khong doi duoc duong dan sang WSL. Kiem tra WSL $Distro da cai chua." }
    $quoted = ($Arguments | ForEach-Object { "'" + ($_ -replace "'", "'\''") + "'" }) -join ' '
    # PowerShell 5.1: stderr cua lenh ngoai bi coi la loi khi bi chuyen huong, khong dung o dong dau tien
    $ErrorActionPreference = 'Continue'
    & wsl.exe -d $Distro -- bash -lc "cd '$wslRepo' && $EnvPrefix bash tools/$Script $quoted"
    exit $LASTEXITCODE
}
