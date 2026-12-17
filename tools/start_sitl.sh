#!/usr/bin/env bash
# SITL de bay tay bang Mission Planner (TCP 127.0.0.1:5760). Tham so luu trong ~/sitl_live/eeprom.bin
source "$(dirname "$0")/env.sh"
if ss -ltnH 'sport = :5760' | grep -q .; then echo "SITL da chay (cong 5760 dang mo)"; exit 0; fi
[ -x "$SITL_BIN" ] || { echo "Khong thay $SITL_BIN. Chay tools/setup/install_sitl.sh"; exit 1; }
D="$HOME/sitl_live"; mkdir -p "$D"; cp -r "$DRONE_ROOT/scripts" "$D/"
cd "$D" || exit 1
# SITL chi doc model theo duong dan tuong doi: chep vao thu muc chay
cp "$DRONE_ROOT/models/tarot650_3.9kg.json" "$D/"
# SITL 4.7 tu thoat khi tien trinh cha mat (SITL_State.cpp): bash -c o lai lam cha, khong exec
nohup bash -c '"$@"; echo "SITL thoat, ma $?"' sitl "$SITL_BIN" --model "quad:tarot650_3.9kg.json" --speedup 1 \
  --defaults "$DEFAULTS" --home "$HOME_LOC" -I0 --sim-address=127.0.0.1 > "$D/sitl.out" 2>&1 &
sleep 2
echo "SITL Tarot 650 3,9 kg dang chay. Mission Planner: TCP 127.0.0.1 cong 5760. Log: $D/sitl.out"
