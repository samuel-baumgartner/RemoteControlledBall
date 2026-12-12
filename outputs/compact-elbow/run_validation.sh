#!/usr/bin/env bash
set -euo pipefail
project_root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)"
export PYTHONHOME="$project_root/reports/v9-resume/deps/squashfs-root/usr"
export PATH="$project_root/reports/v9-resume/deps:$PATH"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
"$PYTHONHOME/bin/python" "$project_root/outputs/compact-elbow/build_compact_elbow.py"
"$PYTHONHOME/bin/python" "$project_root/outputs/compact-elbow/compare_compact.py"
"$PYTHONHOME/bin/python" "$project_root/outputs/compact-elbow/verify_compact.py"
"$PYTHONHOME/bin/python" "$project_root/outputs/compact-elbow/verify_final.py"
"$PYTHONHOME/bin/python" "$project_root/outputs/compact-elbow/verify_drive.py"
"$PYTHONHOME/bin/python" "$project_root/outputs/compact-elbow/verify_minima.py"
"$PYTHONHOME/bin/python" "$project_root/outputs/compact-elbow/verify_bores.py"
"$PYTHONHOME/bin/python" "$project_root/outputs/compact-elbow/verify_mount_final.py"
xvfb-run -a -s '-screen 0 1600x1200x24 +extension GLX' env LD_PRELOAD=/lib/x86_64-linux-gnu/libfontconfig.so.1 FONTCONFIG_FILE=/etc/fonts/fonts.conf FONTCONFIG_PATH=/etc/fonts "$PYTHONHOME/bin/freecad" "$project_root/outputs/compact-elbow/render.FCMacro"
/usr/bin/python3 "$project_root/outputs/compact-elbow/make_montage.py"

"$PYTHONHOME/bin/python" "$project_root/outputs/compact-elbow/clear_legacy_proxies.py" --verify-only
