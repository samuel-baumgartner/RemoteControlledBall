#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
source newton_setup/require_remote.sh
cat ~/.agents/remote-work/POLICY.md
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
P=newton_setup/.venv/bin/python
$P newton_setup/build_asset.py
$P -u newton_setup/validate.py > outputs/newton-bootstrap/validate.log 2>&1
$P -u newton_setup/isaac_probe.py > outputs/newton-bootstrap/isaac-probe.log 2>&1
$P -u newton_setup/rl_smoke.py > outputs/newton-bootstrap/rl.log 2>&1
$P newton_setup/export_policy.py
python3 outputs/newton-bootstrap/export_esp_policy.py outputs/newton-bootstrap/policy.json --output outputs/newton-bootstrap/policy.h
LIBGL_ALWAYS_SOFTWARE=1 MUJOCO_GL=glfw xvfb-run -a -s '-screen 0 1024x768x24' $P newton_setup/render.py > outputs/newton-bootstrap/render.log 2>&1
