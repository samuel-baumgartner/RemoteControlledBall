#!/usr/bin/env bash
# Run from the project root on pop-os. Supply an empty output directory.
set -euo pipefail
output=$(realpath -m "${1:?Choose a new output directory}")
scripts=$(dirname "$(realpath "$0")")
base=$(dirname "$(dirname "$scripts")")
r2="$base/arm-styling-r2/Ø220-Arm-exterior.cached.sc"
r3="$base/arm-styling-r3/Ø220-Arm-slim.cached.sc"
r3_scripts="$base/arm-styling-r3/scripts"
fc_root="$PWD/reports/v9-resume/deps/squashfs-root/usr"
scratch=$(mktemp -d /tmp/rcball-arm-r4.XXXXXXXX)
printf 'Working directory %s\n' "$scratch"
export TMPDIR="$scratch" RAYON_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1

mkdir -p "$output"
cached="$output/Ø220-Arm-clean.cached.sc"
for artifact in "$cached" "$cached.bak" "$output/parts" "$output/before-after.png" "$output/verification.json"; do
    if [[ -e "$artifact" ]]; then
        printf 'Output already exists: %s\n' "$artifact" >&2
        exit 1
    fi
done

isolated=(env -u DISPLAY -u WAYLAND_DISPLAY QT_QPA_PLATFORM=offscreen)
"${isolated[@]}" PREFIX="$fc_root" PYTHONHOME="$fc_root" PYTHONPATH="$fc_root/lib" \
    LD_LIBRARY_PATH="$fc_root/lib" "$fc_root/bin/python" "$scripts/build_parts.py" \
    "$r2" "$r3" "$scratch/parts" "$scratch/construction.json"
python "$r3_scripts/overlay.py" "$r2" "$scratch/preview-input.sc" --parts "$scratch/parts"
mv "$scratch/parts" "$output/parts"
"${isolated[@]}" python "$r3_scripts/studio.py" save "$scratch/preview-input.sc" "$cached" \
    "$scratch/save.json" >"$scratch/save.log" 2>&1
if [[ -f "$cached.bak" ]]; then
    mv "$cached.bak" "$scratch/"
fi
"${isolated[@]}" solidcraft-cli bench-open "$cached" --max-file-size 3GB --debug \
    >"$scratch/bench-open.log" 2>&1

for rev in r3 r4; do
    source="$r3"
    if [[ "$rev" == r4 ]]; then source="$cached"; fi
    env -u WAYLAND_DISPLAY SOLIDCRAFT_GPU=hardware QT_QPA_PLATFORM=xcb xvfb-run -a \
        python "$r3_scripts/studio.py" detail "$source" "$scratch/detail-$rev.png" \
        "$scratch/detail-$rev.json" >"$scratch/render-$rev.log" 2>&1
    "${isolated[@]}" python "$r3_scripts/studio.py" profiles "$source" "$scratch" \
        "$scratch/profiles-$rev.json" >"$scratch/profiles-$rev.log" 2>&1
done
python "$scripts/handoff.py" "$r2" "$r3" "$cached" "$scratch"
rm -r -- "$scratch"
