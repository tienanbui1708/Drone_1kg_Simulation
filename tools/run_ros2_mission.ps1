# Tang 3 mission chuan bang 3 node (mission_node, payload_node, monitor_node)
#   .\tools\run_ros2_mission.ps1               # vat ly SITL (co pin, servo SERVO5)
#   .\tools\run_ros2_mission.ps1 -Gazebo       # vat ly Gazebo, tai 1 kg roi that
#   .\tools\run_ros2_mission.ps1 -Gazebo -Gui  # nhu tren, co cua so 3D
#   .\tools\run_ros2_mission.ps1 -Su_co rc     # mat RC khi cach H 100 m (rc | pin)
param([switch]$Gazebo, [switch]$Gui, [ValidateSet('', 'rc', 'pin')][string]$Su_co = '')
. "$PSScriptRoot\_wsl.ps1"
$backend = if ($Gazebo) { 'gz' } else { 'sitl' }
$prefix = ''
if ($Gui) { $prefix += 'GZ_GUI=1 ' }
if ($Su_co) { $prefix += "INJECT_FS=$Su_co " }
Invoke-DroneWsl 'ros2_run.sh' @($backend, 'mission') $prefix
