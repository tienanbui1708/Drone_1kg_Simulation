# Bai T1.2 (Tang 1, ArduPilot SITL). Chay: .\tools\run_t12.ps1 [live] [model.json]
# Ket qua: logs/T1.2_runs/<ngay_gio>/ket_qua.md
. "$PSScriptRoot\_wsl.ps1"
Invoke-DroneWsl 'sitl_run.sh' (@('t12') + $args)
