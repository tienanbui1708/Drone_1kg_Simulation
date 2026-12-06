# Bai T1.3 (Tang 1, ArduPilot SITL). Chay: .\tools\run_t13.ps1 [live] [model.json]
# Ket qua: logs/T1.3_runs/<ngay_gio>/ket_qua.md
. "$PSScriptRoot\_wsl.ps1"
Invoke-DroneWsl 'sitl_run.sh' (@('t13') + $args)
