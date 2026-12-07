# Bai Lua (Tang 1, SITL): kiem thu scripts/tha_tai.lua va scripts/canh_bao.lua. Chay: .\tools\run_lua.ps1
# Ket qua: logs/Lua_runs/<ngay_gio>/ket_qua.md
. "$PSScriptRoot\_wsl.ps1"
Invoke-DroneWsl 'sitl_run.sh' (@('lua') + $args)
