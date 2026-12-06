# T2.3 Tha tai 1 kg that o D roi RTL (Gazebo). .\tools\run_t23.ps1 [-Gui]
param([switch]$Gui)
. "$PSScriptRoot\_wsl.ps1"
$prefix = if ($Gui) { 'GZ_GUI=1' } else { '' }
Invoke-DroneWsl 'gz_t23.sh' @() $prefix
