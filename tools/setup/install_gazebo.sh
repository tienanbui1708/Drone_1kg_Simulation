#!/usr/bin/env bash
# Tang 2: Gazebo Harmonic + plugin ardupilot_gazebo (WSL Ubuntu 24.04)
#   bash tools/setup/install_gazebo.sh
set -e
sudo apt-get update
sudo apt-get install -y curl lsb-release gnupg
sudo curl -sSL https://packages.osrfoundation.org/gazebo.gpg -o /usr/share/keyrings/pkgs-osrf-archive-keyring.gpg
echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/pkgs-osrf-archive-keyring.gpg] http://packages.osrfoundation.org/gazebo/ubuntu-stable $(lsb_release -cs) main" \
  | sudo tee /etc/apt/sources.list.d/gazebo-stable.list > /dev/null
sudo apt-get update
sudo apt-get install -y gz-harmonic libgz-sim8-dev rapidjson-dev libopencv-dev \
  libgstreamer1.0-dev libgstreamer-plugins-base1.0-dev gstreamer1.0-plugins-bad gstreamer1.0-libav gstreamer1.0-gl

GZ_AP="$HOME/ardupilot_gazebo"
[ -d "$GZ_AP" ] || git clone https://github.com/ArduPilot/ardupilot_gazebo "$GZ_AP"
cd "$GZ_AP"
mkdir -p build && cd build
cmake .. -DCMAKE_BUILD_TYPE=RelWithDebInfo
# Moi luong bien dich C++ can ~1-2 GB RAM: gioi han so luong theo RAM cua WSL (may 16 GB chay -j8 bi het RAM)
JOBS=$(( $(free -g | awk '/^Mem:/{print $2}') / 2 )); [ "$JOBS" -ge 1 ] || JOBS=1; [ "$JOBS" -le "$(nproc)" ] || JOBS=$(nproc)
make -j"$JOBS"

if ! grep -q "ardupilot_gazebo/build" "$HOME/.profile"; then
  cat >> "$HOME/.profile" <<PROFILE
# ardupilot_gazebo (tools/setup/install_gazebo.sh)
export GZ_VERSION=harmonic
export GZ_SIM_SYSTEM_PLUGIN_PATH=$GZ_AP/build:\${GZ_SIM_SYSTEM_PLUGIN_PATH}
export GZ_SIM_RESOURCE_PATH=$GZ_AP/models:$GZ_AP/worlds:\${GZ_SIM_RESOURCE_PATH}
PROFILE
fi
echo "Xong. Go: source ~/.profile"
