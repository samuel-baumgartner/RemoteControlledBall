#!/usr/bin/env bash
set -euo pipefail
own="$(cd -- "$(dirname -- "$0")" && pwd -P)"
root="$(realpath "$own/../..")"
work="${SC_RUNTIME:?Use private scratch}"
export PYTHONHOME="$root/reports/v9-resume/deps/squashfs-root/usr"
export PYTHONPATH="$own:$PYTHONHOME/lib"
export PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 QT_QPA_PLATFORM=offscreen
export TMPDIR="$work/tmp" XDG_CONFIG_HOME="$work/config" XDG_CACHE_HOME="$work/cache"
mkdir -p "$TMPDIR" "$XDG_CONFIG_HOME" "$XDG_CACHE_HOME"
unset DISPLAY WAYLAND_DISPLAY
ulimit -c 0
exec bwrap --ro-bind / / --proc /proc --dev /dev --bind "$work" "$work" --chdir "$work" \
    --die-with-parent "$PYTHONHOME/bin/python" "$own/$1" "${@:2}"
