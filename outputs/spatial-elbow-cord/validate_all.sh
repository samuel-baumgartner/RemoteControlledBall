#!/usr/bin/env bash
set -euo pipefail
cord_dir=$(cd "$(dirname "$0")" && pwd)
chmod u+w "$cord_dir/Ball_v8_spatial_elbows.FCStd" 2>/dev/null || true
"$cord_dir/run.sh" build.py
for script in proof.py verify.py environment.py verify_fasteners.py geometry_evidence.py persistence.py copy_semantics.py; do "$cord_dir/run.sh" "$script"; done
"$cord_dir/slider.sh"
"$cord_dir/run.sh" finalize_model.py
"$cord_dir/render.sh"
for script in verify.py environment.py verify_fasteners.py geometry_evidence.py persistence.py; do "$cord_dir/run.sh" "$script"; done
"$cord_dir/slider.sh"
"$cord_dir/run.sh" export_prints.py
"$cord_dir/run.sh" verify_meshes.py
"$cord_dir/run.sh" export_metal.py
python3 "$cord_dir/package.py"
