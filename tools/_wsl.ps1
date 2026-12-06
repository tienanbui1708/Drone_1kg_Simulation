# Ham chung: goi script bash trong WSL Ubuntu tu thu muc du an (dot-source file nay)
$ErrorActionPreference = 'Stop'
$Distro = if ($env:DRONE_WSL_DISTRO) { $env:DRONE_WSL_DISTRO } else { 'Ubuntu' }
$RepoWin = Split-Path -Parent $PSScriptRoot

function Invoke-DroneWsl {
    param(
        [Parameter(Mandatory)] [string] $Script,
        [string[]] $Arguments = @(),
        [string] $EnvPrefix = ''
    )
    $repo = $RepoWin -replace '\', '/'
    $wslRepo = (& wsl.exe -d $Distro -- wslpath -a "$repo" | Out-String).Trim()
    if (-not $wslRepo) { Write-Error "Khong doi duoc duong dan sang WSL. Kiem tra WSL $Distro da cai chua." }
    $quoted = ($Arguments | ForEach-Object { "'" + ($_ -replace "'", "'\''") + "'" }) -join ' '
    & wsl.exe -d $Distro -- bash -lc "cd '$wslRepo' && $EnvPrefix bash tools/$Script $quoted"
    exit $LASTEXITCODE
}
