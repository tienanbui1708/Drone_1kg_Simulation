#!/usr/bin/env bash
# Gazebo co cua so + SITL (JSON) de bay tay. --khong-tai: drone 2,9 kg
source "$(dirname "$0")/env.sh"
if pgrep -f "gz sim" >/dev/null || ss -ltnH 'sport = :5760' | grep -q .; then
  echo "KHONG CHAY: dang co phien mo phong khac. Chay .\tools\stop_gz.ps1 truoc"; exit 1; fi
TAI=1; [ "$1" = "--khong-tai" ] && TAI=0
D="$HOME/gz_live"; mkdir -p "$D"; cp -r "$DRONE_ROOT/scripts" "$D/"
python3 gazebo/gen_world.py --tai "$TAI" -o "$D/tarot_runway.sdf" >/dev/null
cd "$D" || exit 1
nohup gz sim -r -v 2 "$D/tarot_runway.sdf" > "$D/gz.out" 2>&1 &
sleep 5
# SITL 4.7 tu thoat khi tien trinh cha mat (SITL_State.cpp): bash -c o lai lam cha, khong exec
nohup bash -c '"$@"; echo "SITL thoat, ma $?"' sitl "$SITL_BIN" --model JSON --speedup 1 --defaults "$DEFAULTS,$PARAM_DIR/gz_tarot650.param" \
  --home "$HOME_LOC" -I0 --sim-address=127.0.0.1 > "$D/sitl.out" 2>&1 &
echo "Gazebo + SITL dang chay (tai $TAI kg). Mission Planner: TCP 127.0.0.1 cong 5760."
echo "Tha tai bang tay: bash tools/gz_detach.sh. Bay xong: .\tools\stop_gz.ps1"
