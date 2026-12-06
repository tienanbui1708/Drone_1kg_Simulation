#!/usr/bin/env bash
# Tang 1: cai ArduPilot SITL trong WSL Ubuntu 24.04 (khoang 20-30 phut)
#   bash tools/setup/install_sitl.sh
set -e
AP="${ARDUPILOT_HOME:-$HOME/ardupilot}"
if [ ! -d "$AP" ]; then
  git clone --recurse-submodules https://github.com/ArduPilot/ardupilot.git "$AP"
fi
cd "$AP"
# Tao ~/venv-ardupilot (pymavlink, MAVProxy, ...) va cai trinh bien dich
Tools/environment_install/install-prereqs-ubuntu.sh -y
source "$HOME/venv-ardupilot/bin/activate"
pip install matplotlib pymavlink
./waf configure --board sitl
./waf copter
echo "Xong. File chay: $AP/build/sitl/bin/arducopter"
echo "Mo lai cua so Ubuntu (hoac: source ~/.profile) de nap bien moi truong."
