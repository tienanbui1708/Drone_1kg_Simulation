#!/usr/bin/env bash
# Tat moi SITL dang chay (ca SITL cua bai thu)
source "$(dirname "$0")/env.sh"
if cho_tat "arducopter"; then echo "Da tat"; else echo "CHUA TAT DUOC: go wsl --shutdown trong PowerShell"; exit 1; fi
