# T2.2 Tai lech tam 1-2 cm (Gazebo). .\tools\run_t22.ps1 [-Gui] ["0 0" "-2 0" ...]
param([switch]$Gui, [Parameter(ValueFromRemainingArguments = $true)][string[]]$Lech = @())
. "$PSScriptRoot\_wsl.ps1"
$prefix = if ($Gui) { 'GZ_GUI=1' } else { '' }
Invoke-DroneWsl 'gz_t22.sh' $Lech $prefix
