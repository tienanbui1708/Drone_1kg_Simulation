# Tang 3 demo: GUIDED, Arm, cat canh 10 m, treo 10 s, ha canh, hoan toan qua ROS 2
#   .\tools\run_ros2_demo.ps1               # vat ly SITL
#   .\tools\run_ros2_demo.ps1 -Gazebo -Gui  # vat ly Gazebo, co cua so 3D
param([switch]$Gazebo, [switch]$Gui)
. "$PSScriptRoot\_wsl.ps1"
$backend = if ($Gazebo) { 'gz' } else { 'sitl' }
$prefix = if ($Gui) { 'GZ_GUI=1' } else { '' }
Invoke-DroneWsl 'ros2_run.sh' @($backend, 'demo') $prefix
