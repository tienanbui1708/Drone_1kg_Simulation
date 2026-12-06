#!/usr/bin/env bash
# Tang 3: bash tools/ros2_run.sh <sitl|gz> <demo|mission>
#   INJECT_FS=rc  : mat RC khi cach H 100 m;  INJECT_FS=pin : pin yeu (chi vat ly SITL)
#   GZ_GUI=1      : mo cua so 3D Gazebo
source "$(dirname "$0")/env.sh"
BACKEND="${1:-sitl}"; MODE="${2:-mission}"
GUI=(); [ "${GZ_GUI:-0}" = "1" ] && GUI=(--gui)
python3 -m sim.run ros2 --backend "$BACKEND" --ros-mode "$MODE" --inject "${INJECT_FS:-}" "${GUI[@]}"
rc=$?
echo "SCRIPT_RC=$rc"
exit $rc
