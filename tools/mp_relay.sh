#!/usr/bin/env bash
# Tram chuyen tiep cho Mission Planner (cong 5780). --tat de tat.
# Tham so khac chuyen thang cho sim.mp_relay, vi du: --nhanh 127.0.0.1:14551 (node ROS 2 giam_sat_mavlink)
source "$(dirname "$0")/env.sh"
if [ "$1" = "--tat" ]; then cho_tat "sim.mp_relay" && echo "Da tat tram chuyen tiep"; exit 0; fi
if pgrep -f "sim.mp_relay" >/dev/null; then echo "Tram chuyen tiep da chay (cong 5780). Muon doi nhanh: tat roi bat lai"; exit 0; fi
nohup python3 -m sim.mp_relay "$@" > "$HOME/mp_relay.log" 2>&1 &
sleep 1
echo "Tram chuyen tiep dang chay. Mission Planner: TCP 127.0.0.1 cong 5780. Log: ~/mp_relay.log"
[ $# -gt 0 ] && echo "Tham so them: $*"
exit 0
