#!/usr/bin/env bash
# Doi chieu ly thuyet (khong can SITL): ga treo, PWM treo, cong suat theo tai
source "$(dirname "$0")/env.sh"
python3 -m sim.ly_thuyet "$@"
