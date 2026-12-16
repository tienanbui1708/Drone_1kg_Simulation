#!/usr/bin/env bash
# Tang 1: cai ArduPilot SITL trong WSL Ubuntu 24.04 (khoang 20-30 phut)
#   bash tools/setup/install_sitl.sh
set -e
AP="${ARDUPILOT_HOME:-$HOME/ardupilot}"
# Ban on dinh ArduCopter 4.7.2 (commit fb773567). Tu 4.7 nhieu tham so doi ten va doi don vi sang m, m/s
# (WPNAV_SPEED -> WP_SPD, RTL_ALT -> RTL_ALT_M, SRn_* -> MAVn_*); params/*.param da dung ten moi.
# Doi ban: AP_TAG=Copter-x.y.z bash tools/setup/install_sitl.sh, roi chay lai install_ros2.sh (build DDS).
AP_TAG="${AP_TAG:-Copter-4.7.2}"
if [ ! -d "$AP" ]; then
  git clone https://github.com/ArduPilot/ardupilot.git "$AP"
fi
cd "$AP"
git fetch --tags -q
git checkout -q "$AP_TAG"
git submodule update --init --recursive
echo "ArduPilot: $(git describe --tags --always) ($(git rev-parse --short=8 HEAD))"
# Tao ~/venv-ardupilot (pymavlink, MAVProxy, ...) va cai trinh bien dich
Tools/environment_install/install-prereqs-ubuntu.sh -y
source "$HOME/venv-ardupilot/bin/activate"
pip install matplotlib pymavlink
# Doi ban thi xoa build cu, tranh lan file sinh ra cua ban truoc
./waf distclean >/dev/null 2>&1 || true
./waf configure --board sitl
./waf copter
echo "Xong. File chay: $AP/build/sitl/bin/arducopter"
echo "Mo lai cua so Ubuntu (hoac: source ~/.profile) de nap bien moi truong."
