#!/usr/bin/env bash
# Chay mot bai: bash tools/sitl_run.sh t11 [live] [model.json] [--backend gz] ...
source "$(dirname "$0")/env.sh"
python3 -m sim.run "$@"
rc=$?
echo "SCRIPT_EXIT=$rc"
exit $rc
