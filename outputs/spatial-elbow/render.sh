#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
export PYTHONHOME="$PWD/reports/v9-resume/deps/squashfs-root/usr"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
xvfb-run -a -s '-screen 0 1600x1200x24 +extension GLX' env LD_PRELOAD=/lib/x86_64-linux-gnu/libfontconfig.so.1 FONTCONFIG_FILE=/etc/fonts/fonts.conf FONTCONFIG_PATH=/etc/fonts "$PYTHONHOME/bin/freecad" "$PWD/outputs/spatial-elbow/render.FCMacro"
