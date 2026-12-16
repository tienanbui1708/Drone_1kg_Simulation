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
  python3-rosdep python3-vcstool python3-pip openjdk-17-jdk-headless
# pymavlink cho payload_node (python he thong ma ROS 2 dung). Goi thang /usr/bin/python3: ~/.profile
# (do install-prereqs-ubuntu.sh them) bat san venv-ardupilot, khi do "python3" la python cua venv
/usr/bin/python3 -m pip install --user --break-system-packages pymavlink

# Micro-XRCE-DDS-Gen: ArduPilot can de build ho tro DDS.
# Copter-4.7.2 dung v4.7.1 (theo CI .github/workflows/colcon.yml cua tag); Copter-4.6.x can v4.5.1
# (DDSGEN_TAG=v4.5.1). May da cai ban khac thi script tu checkout dung ban va build lai.
DDSGEN_TAG="${DDSGEN_TAG:-v4.7.1}"
DDSGEN="$HOME/Micro-XRCE-DDS-Gen"
[ -d "$DDSGEN" ] || git clone --recurse-submodules https://github.com/ardupilot/Micro-XRCE-DDS-Gen.git "$DDSGEN"
if [ "$(cd "$DDSGEN" && git describe --tags --exact-match 2>/dev/null)" != "$DDSGEN_TAG" ] \
   || [ ! -x "$DDSGEN/scripts/microxrceddsgen" ]; then
  # Gradle cua Micro-XRCE-DDS-Gen khong chay voi Java 21 (mac dinh Ubuntu 24.04): dung JDK 17
  (cd "$DDSGEN" && git fetch --tags -q && git checkout -q "$DDSGEN_TAG" && git submodule update --init --recursive \
    && JAVA_HOME=/usr/lib/jvm/java-17-openjdk-amd64 ./gradlew assemble)
fi
grep -q "Micro-XRCE-DDS-Gen/scripts" "$HOME/.profile" || echo "export PATH=\$PATH:$DDSGEN/scripts" >> "$HOME/.profile"
export PATH="$PATH:$DDSGEN/scripts"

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
# ardupilot_msgs tro toi ma nguon ArduPilot: doi ban ArduPilot thi chay lai script nay de build lai
colcon build --packages-up-to micro_ros_agent ardupilot_msgs

# Build lai SITL co DDS
cd "$AP"
source "$HOME/venv-ardupilot/bin/activate"
./waf distclean >/dev/null 2>&1 || true
# Tu 4.7 co la --enable-DDS (chu hoa); --enable-dds chu thuong van duoc waf nhan nhung KHONG bat DDS
./waf configure --board sitl --enable-DDS
./waf copter
grep -q "AP_DDS_ENABLED=1" build/c4che/sitl_cache.py || { echo "LOI: SITL chua bat DDS"; exit 1; }
echo "Xong. Tiep theo: bash tools/setup/build_drone_gd1.sh"
