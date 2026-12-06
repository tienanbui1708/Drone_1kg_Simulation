# Dua camera Gazebo ve drone va bam theo. -TuDo: chi dua ve, khong bam theo
param([switch]$TuDo)
. "$PSScriptRoot\_wsl.ps1"
$a = if ($TuDo) { @('--tu-do') } else { @() }
Invoke-DroneWsl 'gz_cam.sh' $a
