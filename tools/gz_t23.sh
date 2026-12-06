#!/usr/bin/env bash
# T2.3 tha tai 1 kg that o D roi RTL. GZ_GUI=1 de xem khoi tai roi
source "$(dirname "$0")/env.sh"
GUI=(); [ "${GZ_GUI:-0}" = "1" ] && GUI=(--gui)
python3 -m sim.run t23 "${GUI[@]}"
