#!/usr/bin/env bash
set -euo pipefail
cord_dir=$(cd "$(dirname "$0")" && pwd)
cord_project=$(cd "$cord_dir/../.." && pwd)
if [[ -z "${PYTHONHOME:-}" && -d "$cord_project/reports/v9-resume/deps/squashfs-root/usr" ]]; then export PYTHONHOME="$cord_project/reports/v9-resume/deps/squashfs-root/usr"; fi
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
export SPATIAL_REQUIRE_DRIVE=1
export SPATIAL_SLIDER_MODEL="${SPATIAL_SLIDER_MODEL:-$cord_dir/Ball_v8_spatial_elbows_compact.FCStd}"
export SPATIAL_SLIDER_OUTPUT="${SPATIAL_SLIDER_OUTPUT:-$cord_dir/slider-check}"
if [[ -f "$cord_project/outputs/compact-elbow/compact_elbow_sliders.FCMacro" ]]; then
 export SPATIAL_SLIDER_MACRO="${SPATIAL_SLIDER_MACRO:-$cord_project/outputs/compact-elbow/compact_elbow_sliders.FCMacro}"
 export CORD_SLIDER_VERIFIER="${CORD_SLIDER_VERIFIER:-$cord_project/outputs/compact-elbow/verify_spatial_elbow_sliders.py}"
else
 export SPATIAL_SLIDER_MACRO="${SPATIAL_SLIDER_MACRO:-$cord_dir/integration/compact_elbow_sliders.FCMacro}"
 export CORD_SLIDER_VERIFIER="${CORD_SLIDER_VERIFIER:-$cord_dir/integration/verify_spatial_elbow_sliders.py}"
fi
mkdir -p "$SPATIAL_SLIDER_OUTPUT"
xvfb-run -a -s '-screen 0 1600x1200x24 +extension GLX' env LD_PRELOAD=/lib/x86_64-linux-gnu/libfontconfig.so.1 FONTCONFIG_FILE=/etc/fonts/fonts.conf FONTCONFIG_PATH=/etc/fonts "${FREECAD_GUI:-$PYTHONHOME/bin/freecad}" "$cord_dir/slider_check.FCMacro"
