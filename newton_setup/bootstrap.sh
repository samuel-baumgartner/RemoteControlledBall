#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
source newton_setup/require_remote.sh
uv venv --python 3.12 newton_setup/.venv
curl -fL https://github.com/isaac-sim/IsaacLab/archive/refs/tags/v3.0.0.tar.gz -o newton_setup/isaaclab-v3.tar.gz
sha256sum -c newton_setup/upstream-archive.sha256
tar -xzf newton_setup/isaaclab-v3.tar.gz -C newton_setup
uv pip install --python newton_setup/.venv/bin/python -r newton_setup/requirements-cpu.lock --extra-index-url https://download.pytorch.org/whl/cpu --index-strategy unsafe-best-match
for component in isaaclab isaaclab_newton isaaclab_ov isaaclab_physx isaaclab_experimental isaaclab_visualizers; do
 uv pip install --python newton_setup/.venv/bin/python --no-deps -e "newton_setup/IsaacLab-3.0.0/source/$component"
done
