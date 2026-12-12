#!/usr/bin/env bash
set -euo pipefail
cord_dir=$(cd "$(dirname "$0")" && pwd)
cord_project=$(cd "$cord_dir/../.." && pwd)
if [[ -z "${FREECAD_PYTHON:-}" && -x "$cord_project/reports/v9-resume/deps/squashfs-root/usr/bin/python" ]]; then
 export PYTHONHOME="$cord_project/reports/v9-resume/deps/squashfs-root/usr"
 export FREECAD_PYTHON="$PYTHONHOME/bin/python"
 export PATH="$cord_project/reports/v9-resume/deps:$PATH"
fi
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
"${FREECAD_PYTHON:-python3}" "$cord_dir/${1:-build.py}"
