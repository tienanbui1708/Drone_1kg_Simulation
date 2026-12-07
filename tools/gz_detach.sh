#!/usr/bin/env bash
# Tha tai bang tay khi dang bay trong Gazebo (thao khop DetachableJoint)
source "$(dirname "$0")/env.sh"
if ! pgrep -f '[g]z sim' >/dev/null; then echo "Gazebo chua chay: mo truoc bang .\tools\start_gz.ps1"; exit 1; fi
gz topic -t /tarot650/payload/detach -m gz.msgs.Empty -p "" && echo "Da tha tai"
