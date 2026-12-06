#!/usr/bin/env bash
# Tha tai bang tay khi dang bay trong Gazebo (thao khop DetachableJoint)
source "$(dirname "$0")/env.sh"
gz topic -t /tarot650/payload/detach -m gz.msgs.Empty -p "" && echo "Da tha tai"
