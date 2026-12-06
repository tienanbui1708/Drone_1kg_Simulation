# Bai T1.5 (Tang 1, ArduPilot SITL). Chay: .\tools\run_t15.ps1 [live] [model.json]
# Ket qua: logs/T1.5_runs/<ngay_gio>/ket_qua.md
. "$PSScriptRoot\_wsl.ps1"
Invoke-DroneWsl 'sitl_run.sh' (@('t15') + $args)
