#!/usr/bin/env bash
set -euo pipefail
root=$(cd "$(dirname "$0")/../.." && pwd)
[[ $(hostname) == pop-os ]] || { echo 'Remote pop-os only'; exit 1; }
export PYTHONHOME="$root/reports/v9-resume/deps/squashfs-root/usr"
export PYTHONPATH="$PYTHONHOME/lib${PYTHONPATH:+:$PYTHONPATH}"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 QT_QPA_PLATFORM=offscreen
unset DISPLAY WAYLAND_DISPLAY
exec "$PYTHONHOME/bin/python" "$root/outputs/elbow-motor-overlap-audit/${1:-audit.py}"
