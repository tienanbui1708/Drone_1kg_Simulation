# Tram chuyen tiep Mission Planner (cong 5780). .\tools\mp_relay.ps1 [-Tat]
param([switch]$Tat)
. "$PSScriptRoot\_wsl.ps1"
$a = if ($Tat) { @('--tat') } else { @() }
Invoke-DroneWsl 'mp_relay.sh' $a
