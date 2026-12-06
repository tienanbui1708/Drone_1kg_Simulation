#!/usr/bin/env bash
# Tang 1: cai ArduPilot SITL trong WSL Ubuntu 24.04 (khoang 20-30 phut)
#   bash tools/setup/install_sitl.sh
set -e
AP="${ARDUPILOT_HOME:-$HOME/ardupilot}"
# Ban on dinh cung dong firmware Pixhawk that. Ban master doi ten nhieu tham so (WPNAV_SPEED -> WP_SPD,
# RTL_ALT -> RTL_ALT_M, SRn_* -> MAVn_*) va bo qua khong bao loi, nen tarot650_base.param mat tac dung.
AP_TAG="${AP_TAG:-Copter-4.6.3}"
if [ ! -d "$AP" ]; then
  git clone https://github.com/ArduPilot/ardupilot.git "$AP"
fi
cd "$AP"
git fetch --tags -q
git checkout -q "$AP_TAG"
git submodule update --init --recursive
# Tao ~/venv-ardupilot (pymavlink, MAVProxy, ...) va cai trinh bien dich
Tools/environment_install/install-prereqs-ubuntu.sh -y
source "$HOME/venv-ardupilot/bin/activate"
pip install matplotlib pymavlink
./waf configure --board sitl
./waf copter
echo "Xong. File chay: $AP/build/sitl/bin/arducopter"
echo "Mo lai cua so Ubuntu (hoac: source ~/.profile) de nap bien moi truong."
