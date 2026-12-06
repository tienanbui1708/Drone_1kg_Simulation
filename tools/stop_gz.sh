#!/usr/bin/env bash
# Tat Gazebo va moi SITL; doi 4 s, chua tat thi ep tat, kiem tra roi moi bao
source "$(dirname "$0")/env.sh"
ok=0
cho_tat "gz sim" || ok=1
cho_tat "arducopter" || ok=1
if [ $ok -eq 0 ] && ! ss -ltnH 'sport = :5760' | grep -q .; then echo "Da tat"
else echo "CHUA TAT DUOC: go wsl --shutdown trong PowerShell, roi mo lai tram chuyen tiep"; exit 1; fi
