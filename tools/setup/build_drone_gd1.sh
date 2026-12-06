#!/usr/bin/env bash
# Build package drone_gd1 vao ~/ros2_ws (lien ket toi thu muc du an, sua code khong can build lai)
set -e
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
WS="$HOME/ros2_ws"
mkdir -p "$WS/src"
ln -sfn "$ROOT/ros2_ws/src/drone_gd1" "$WS/src/drone_gd1"
source /opt/ros/jazzy/setup.bash
cd "$WS"
colcon build --packages-select drone_gd1 --symlink-install
echo "Xong. Moi cua so moi: source /opt/ros/jazzy/setup.bash; source ~/ros2_ws/install/setup.bash"
