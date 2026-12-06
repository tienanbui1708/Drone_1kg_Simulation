#!/usr/bin/env bash
# Tang 3: ROS 2 Jazzy, micro-ROS Agent, ardupilot_msgs, va build lai SITL co DDS
#   bash tools/setup/install_ros2.sh   (sau install_sitl.sh)
set -e
AP="${ARDUPILOT_HOME:-$HOME/ardupilot}"
sudo apt-get update
sudo apt-get install -y software-properties-common curl
sudo add-apt-repository -y universe
sudo curl -sSL https://raw.githubusercontent.com/ros/rosdistro/master/ros.key -o /usr/share/keyrings/ros-archive-keyring.gpg
echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/ros-archive-keyring.gpg] http://packages.ros.org/ros2/ubuntu $(lsb_release -cs) main" \
  | sudo tee /etc/apt/sources.list.d/ros2.list > /dev/null
sudo apt-get update
sudo apt-get install -y ros-jazzy-ros-base ros-jazzy-geographic-msgs python3-colcon-common-extensions \
  python3-rosdep python3-vcstool default-jre
# pymavlink cho payload_node (python he thong ma ROS 2 dung)
python3 -m pip install --user --break-system-packages pymavlink

# Micro-XRCE-DDS-Gen: ArduPilot can de build ho tro DDS
if ! command -v microxrceddsgen >/dev/null; then
  git clone --recurse-submodules https://github.com/ardupilot/Micro-XRCE-DDS-Gen.git "$HOME/Micro-XRCE-DDS-Gen"
  (cd "$HOME/Micro-XRCE-DDS-Gen" && ./gradlew assemble)
  echo "export PATH=\$PATH:$HOME/Micro-XRCE-DDS-Gen/scripts" >> "$HOME/.profile"
  export PATH="$PATH:$HOME/Micro-XRCE-DDS-Gen/scripts"
fi

# Workspace: micro_ros_agent + ardupilot_msgs
source /opt/ros/jazzy/setup.bash
WS="$HOME/ros2_ws"
mkdir -p "$WS/src"
cd "$WS/src"
[ -d micro-ROS-Agent ] || git clone -b jazzy https://github.com/micro-ROS/micro-ROS-Agent.git
[ -e ardupilot_msgs ] || ln -s "$AP/Tools/ros2/ardupilot_msgs" ardupilot_msgs
cd "$WS"
sudo rosdep init 2>/dev/null || true
rosdep update
rosdep install --from-paths src --ignore-src -r -y
colcon build --packages-up-to micro_ros_agent ardupilot_msgs

# Build lai SITL co DDS
cd "$AP"
source "$HOME/venv-ardupilot/bin/activate"
./waf configure --board sitl --enable-DDS
./waf copter
echo "Xong. Tiep theo: bash tools/setup/build_drone_gd1.sh"
