# Tram chuyen tiep cho DRONE THAT qua cau WiFi ESP32. Chay tren Windows (khong phai WSL):
# Windows 10 khong co che do mang mirrored, goi UDP tu ESP chi toi Windows, khong vao WSL.
#
#   .\tools\mp_relay_drone.ps1                  # nghe ESP o UDP 14550, nhanh sang WSL UDP 14551
#   .\tools\mp_relay_drone.ps1 -KhongWsl        # chi Mission Planner, khong co nhanh ROS 2
#   .\tools\mp_relay_drone.ps1 -CongEsp 14550 -CongWsl 14551
#
# Sau do: Mission Planner noi TCP 127.0.0.1 cong 5780. Trong WSL chay node:
#   ros2 run drone_gd1 giam_sat_mavlink --ros-args -p ket_noi:=udpin:0.0.0.0:14551
# Can Python tren Windows co pymavlink (pip install pymavlink). Tat: Ctrl+C.
# Tram chay tien canh: dong cua so nay la tat tram.
param([int]$CongEsp = 14550, [int]$CongWsl = 14551, [switch]$KhongWsl)
$ErrorActionPreference = 'Stop'
$Repo = Split-Path -Parent $PSScriptRoot

$py = Get-Command python -ErrorAction SilentlyContinue
if (-not $py) { $py = Get-Command py -ErrorAction SilentlyContinue }
if (-not $py) { Write-Error 'Khong tim thay Python tren Windows. Cai Python 3 roi: pip install pymavlink' }

$a = @('-m', 'sim.mp_relay', '--nguon', "udp:0.0.0.0:$CongEsp")
if (-not $KhongWsl) {
    . "$PSScriptRoot\_wsl.ps1"
    $ErrorActionPreference = 'Continue'
    # IP cua WSL doi sau moi lan WSL khoi dong lai, nen lay moi lan chay
    $ip = ((& wsl.exe -d $Distro -- hostname -I | Out-String).Trim() -split '\s+')[0]
    $ErrorActionPreference = 'Stop'
    if (-not $ip) { Write-Error "Khong lay duoc IP cua WSL $Distro. Bat WSL truoc, hoac chay voi -KhongWsl." }
    $a += @('--nhanh', "${ip}:$CongWsl")
    Write-Host "Nhanh ROS 2: WSL $Distro, $ip`:$CongWsl"
}
Write-Host "Drone: UDP $CongEsp (cau WiFi ESP32). Mission Planner: TCP 127.0.0.1 cong 5780."
Push-Location $Repo
try { & $py.Source @a } finally { Pop-Location }
