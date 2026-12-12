#!/usr/bin/env bash
set -euo pipefail
cord_dir=$(cd "$(dirname "$0")" && pwd)
cord_project=$(cd "$cord_dir/../.." && pwd)
export CORD_OUTPUT_DIR="$cord_dir"
if [[ -z "${PYTHONHOME:-}" && -d "$cord_project/reports/v9-resume/deps/squashfs-root/usr" ]]; then export PYTHONHOME="$cord_project/reports/v9-resume/deps/squashfs-root/usr"; fi
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
cd "$cord_dir"
xvfb-run -a -s '-screen 0 1600x1200x24 +extension GLX' env LD_PRELOAD=/lib/x86_64-linux-gnu/libfontconfig.so.1 FONTCONFIG_FILE=/etc/fonts/fonts.conf FONTCONFIG_PATH=/etc/fonts "${FREECAD_GUI:-$PYTHONHOME/bin/freecad}" "$cord_dir/front_closure.FCMacro"
