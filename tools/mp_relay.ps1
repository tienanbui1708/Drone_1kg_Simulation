# Tram chuyen tiep Mission Planner (cong 5780), chay trong WSL voi SITL.
#   .\tools\mp_relay.ps1 [-Tat] [-Nhanh 127.0.0.1:14551]
# -Nhanh: them nhanh UDP chi gui mot chieu, vi du cho node ROS 2 giam_sat_mavlink (cung WSL).
# Drone that qua cau WiFi ESP32: dung tools\mp_relay_drone.ps1 (chay tren Windows).
param([switch]$Tat, [string[]]$Nhanh = @())
. "$PSScriptRoot\_wsl.ps1"
$a = @()
if ($Tat) { $a = @('--tat') } else { foreach ($n in $Nhanh) { $a += @('--nhanh', $n) } }
Invoke-DroneWsl 'mp_relay.sh' $a
