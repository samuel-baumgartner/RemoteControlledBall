#!/usr/bin/env bash
set -euo pipefail
root=$(cd "$(dirname "$0")/../.." && pwd)
export PYTHONHOME="$root/reports/v9-resume/deps/squashfs-root/usr"
export PYTHONPATH="$PYTHONHOME/lib${PYTHONPATH:+:$PYTHONPATH}"
export PATH="$root/reports/v9-resume/deps:$PATH"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 QT_QPA_PLATFORM=offscreen
unset DISPLAY WAYLAND_DISPLAY
exec "$PYTHONHOME/bin/python" "$root/outputs/motor-repack-implementation/$1" "${@:2}"
