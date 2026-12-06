#!/usr/bin/env bash
# T2.2 tai lech tam: bash tools/gz_t22.sh ["0 0" "-2 0" ...]  (cm: truoc phai)
source "$(dirname "$0")/env.sh"
GUI=(); [ "${GZ_GUI:-0}" = "1" ] && GUI=(--gui)
if [ $# -gt 0 ]; then python3 -m sim.run t22 "${GUI[@]}" -- "$@"; else python3 -m sim.run t22 "${GUI[@]}"; fi
