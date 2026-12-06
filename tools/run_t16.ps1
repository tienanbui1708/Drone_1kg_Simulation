# Bai T1.6 (Tang 1, ArduPilot SITL). Chay: .\tools\run_t16.ps1 [live] [model.json]
# Ket qua: logs/T1.6_runs/<ngay_gio>/ket_qua.md
. "$PSScriptRoot\_wsl.ps1"
Invoke-DroneWsl 'sitl_run.sh' (@('t16') + $args)
