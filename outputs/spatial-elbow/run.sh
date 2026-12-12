#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
export PYTHONHOME="$PWD/reports/v9-resume/deps/squashfs-root/usr"
export PATH="$PWD/reports/v9-resume/deps:$PATH"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
"$PYTHONHOME/bin/python" outputs/spatial-elbow/build_spatial.py
"$PYTHONHOME/bin/python" outputs/spatial-elbow/verify_spatial.py
"$PYTHONHOME/bin/python" outputs/spatial-elbow/verify_persistence.py
