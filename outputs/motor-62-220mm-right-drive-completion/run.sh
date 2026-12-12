#!/usr/bin/env bash
set -euo pipefail
ulimit -c 0
owned="$(cd -- "$(dirname -- "$0")" && pwd -P)"
root="$(realpath "$owned/../..")"
[[ $(hostname) == pop-os ]]
cat "$HOME/.agents/remote-work/POLICY.md" >/dev/null
cd "$root"
sha256sum --strict --quiet -c "$owned/inputs.sha256" \
    -c outputs/motor-62-220mm-output-coupling/runtime.sha256
mode="${1:---verify}"
if [[ "$mode" == --verify ]]; then
    cd "$owned"
    sha256sum --strict --quiet -c SHA256SUMS
    exit
fi
[[ "$mode" == --replay || "$mode" == --measure ]]
runtime="$(mktemp -d "$owned/.runtime.XXXXXXXX")"
trap 'rm -rf -- "$runtime"' EXIT
export TMPDIR="$runtime/tmp" XDG_CACHE_HOME="$runtime/cache" XDG_CONFIG_HOME="$runtime/config"
export XDG_STATE_HOME="$runtime/state" XDG_DATA_HOME="$runtime/data"
mkdir -p "$TMPDIR"
export PYTHONHOME="$root/reports/v9-resume/deps/squashfs-root/usr"
export PYTHONPATH_EXTRA="/home/oliver/.cache/uv/archive-v0/D8-4k0-4BlH8o49S"
export PYTHONPATH="$PYTHONHOME/lib:$PYTHONPATH_EXTRA" PYTHONHASHSEED=0 PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 QT_QPA_PLATFORM=offscreen
unset DISPLAY WAYLAND_DISPLAY
phases=(main battery hand hand_stack hand_service pitch pitch_stands named load_contacts integration drawer order combined)
if [[ -n "${2:-}" ]]; then
    case "$2" in main|battery|hand|hand_stack|hand_service|pitch|pitch_stands|named|drawer|order|drawer_candidate|load_contacts|integration|combined|screen) phases=("$2") ;; *) exit 2 ;; esac
fi
for phase in "${phases[@]}"; do
    timeout -k 5s 15m bwrap --ro-bind / / --dev /dev --proc /proc --bind "$owned" "$owned" \
        --chdir "$owned" --die-with-parent "$PYTHONHOME/bin/python" "$owned/$phase.py" "$runtime"
    mkdir -p "$owned/geometry"
    for artifact in "$runtime/"*.json "$runtime/"*.brep; do
        [[ -f "$artifact" ]] || continue
        relative="$(basename "$artifact")"
        [[ "$relative" != *.brep ]] || relative="geometry/$relative"
        if [[ "$mode" == --measure ]]; then
            mv "$artifact" "$owned/$relative"
        else
            cmp "$artifact" "$owned/$relative"
            rm "$artifact"
        fi
    done
done
if [[ "$mode" == --replay ]]; then
    (cd "$owned" && sha256sum --strict --quiet -c SHA256SUMS)
fi
