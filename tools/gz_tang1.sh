#!/usr/bin/env bash
# Chay lai cac bai Tang 1 tren vat ly Gazebo: bash tools/gz_tang1.sh [t12 t13 t14 t17]
# GZ_GUI=1 de mo cua so 3D. t14 = bai T2.1
source "$(dirname "$0")/env.sh"
BAI=("$@"); [ ${#BAI[@]} -eq 0 ] && BAI=(t12 t13 t14 t17)
GUI=(); [ "${GZ_GUI:-0}" = "1" ] && GUI=(--gui)
rc=0
for t in "${BAI[@]}"; do
  python3 -m sim.run "$t" --backend gz "${GUI[@]}" || rc=$?
done
exit $rc
