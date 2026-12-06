# Bai T1.1 (Tang 1, ArduPilot SITL). Chay: .\tools\run_t11.ps1 [live] [model.json]
# Ket qua: logs/T1.1_runs/<ngay_gio>/ket_qua.md
. "$PSScriptRoot\_wsl.ps1"
Invoke-DroneWsl 'sitl_run.sh' (@('t11') + $args)
