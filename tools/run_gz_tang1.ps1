# Tang 2: chay lai T1.2, T1.3, T1.4 (= T2.1), T1.7 tren vat ly Gazebo
#   .\tools\run_gz_tang1.ps1              # ca 4 bai, khoang 30 phut
#   .\tools\run_gz_tang1.ps1 t14          # T2.1
#   .\tools\run_gz_tang1.ps1 t13 t17 -Gui # co cua so 3D
param([switch]$Gui, [Parameter(ValueFromRemainingArguments = $true)][string[]]$Bai = @())
. "$PSScriptRoot\_wsl.ps1"
$prefix = if ($Gui) { 'GZ_GUI=1' } else { '' }
Invoke-DroneWsl 'gz_tang1.sh' $Bai $prefix
