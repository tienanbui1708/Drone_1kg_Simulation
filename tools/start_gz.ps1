# Gazebo co cua so + SITL de bay tay. -KhongTai: drone 2,9 kg
param([switch]$KhongTai)
. "$PSScriptRoot\_wsl.ps1"
$a = if ($KhongTai) { @('--khong-tai') } else { @() }
Invoke-DroneWsl 'start_gz.sh' $a
