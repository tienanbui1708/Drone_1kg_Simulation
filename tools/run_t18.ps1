# Bai T1.8 (Tang 1, ArduPilot SITL). Chay: .\tools\run_t18.ps1 [live] [model.json]
# Ket qua: logs/T1.8_runs/<ngay_gio>/ket_qua.md
. "$PSScriptRoot\_wsl.ps1"
Invoke-DroneWsl 'sitl_run.sh' (@('t18') + $args)
