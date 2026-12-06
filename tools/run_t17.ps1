# Bai T1.7 (Tang 1, ArduPilot SITL). Chay: .\tools\run_t17.ps1 [live] [model.json]
# Ket qua: logs/T1.7_runs/<ngay_gio>/ket_qua.md
. "$PSScriptRoot\_wsl.ps1"
Invoke-DroneWsl 'sitl_run.sh' (@('t17') + $args)
