#!/usr/bin/env bash
# Dua camera Gazebo ve drone (Move To) roi bam theo (Follow). --tu-do: khong bam theo
source "$(dirname "$0")/env.sh"
req() { gz service -s "$1" --reqtype gz.msgs.StringMsg --reptype gz.msgs.Boolean --timeout 2000 --req "data: \"$2\""; }
req /gui/follow ""          # thoat follow cu (free view)
req /gui/move_to tarot650
[ "$1" = "--tu-do" ] || { sleep 1; req /gui/follow tarot650; }
