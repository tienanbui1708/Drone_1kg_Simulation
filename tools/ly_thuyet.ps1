# Doi chieu ly thuyet, khong can SITL. .\tools\ly_thuyet.ps1
. "$PSScriptRoot\_wsl.ps1"
Invoke-DroneWsl 'ly_thuyet.sh' $args
