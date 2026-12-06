# Moi truong chung cho cac script trong WSL (source file nay)
DRONE_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export DRONE_ROOT
export ARDUPILOT_HOME="${ARDUPILOT_HOME:-$HOME/ardupilot}"
# ~/.profile chua bien moi truong Gazebo (GZ_SIM_SYSTEM_PLUGIN_PATH...) do install_gazebo.sh ghi
[ -f "$HOME/.profile" ] && source "$HOME/.profile" >/dev/null 2>&1
# venv do Tools/environment_install/install-prereqs-ubuntu.sh cua ArduPilot tao
[ -f "$HOME/venv-ardupilot/bin/activate" ] && source "$HOME/venv-ardupilot/bin/activate"
export PYTHONUNBUFFERED=1
cd "$DRONE_ROOT" || exit 1

SITL_BIN="$ARDUPILOT_HOME/build/sitl/bin/arducopter"
HOME_LOC="10.7726003,106.6597995,5,0"
# SITL doc lai file tham so nhieu lan khi khoi dong; doc tu /mnt/c rat cham nen chep sang o Linux
PARAM_DIR="$HOME/.drone_params"
mkdir -p "$PARAM_DIR"
cp "$DRONE_ROOT"/params/*.param "$ARDUPILOT_HOME/Tools/autotest/default_params/copter.parm" "$PARAM_DIR/" 2>/dev/null
DEFAULTS="$PARAM_DIR/copter.parm,$PARAM_DIR/tarot650_base.param,$PARAM_DIR/sitl_test.param"

cho_tat() {  # cho_tat <pattern>: TERM, doi 4 s, KILL, kiem tra
  pkill -f "$1" 2>/dev/null
  for _ in 1 2 3 4 5 6 7 8; do pgrep -f "$1" >/dev/null || return 0; sleep 0.5; done
  pkill -9 -f "$1" 2>/dev/null
  sleep 1
  ! pgrep -f "$1" >/dev/null
}
