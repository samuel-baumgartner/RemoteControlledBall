#!/usr/bin/env bash
set -euo pipefail
own="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
root="$(realpath "$own/../..")"
runtime="$(mktemp -d /tmp/rcball-integrated-replay.XXXXXXXX)"
trap 'rm -rf -- "$runtime"' EXIT
export SC_RUNTIME="$runtime"
export SOLIDCRAFT_CLI="$(cat ~/.local/opt/solidcraft-rcball/cli.path)"
export PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 RAYON_NUM_THREADS=1
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MALLOC_ARENA_MAX=2
export QT_QPA_PLATFORM=offscreen SOLIDCRAFT_GPU=cpu
unset DISPLAY WAYLAND_DISPLAY
ulimit -c 0

usage() { printf 'Usage: %s --verify|--replay\n' "$0" >&2; exit 2; }
[[ $# = 1 && ( "$1" = --verify || "$1" = --replay ) ]] || usage
[[ "$("$SOLIDCRAFT_CLI" --version)" = "solidcraft-cli 0.51.2" ]]
(cd "$own" && sha256sum --strict -c SHA256SUMS)
(cd "$root" && sha256sum --strict -c "$own/inputs.sha256")
for package in v6-combined-service close-loaded-right-bay close-hand-operation close-mini560-service \
               close-installed-peers v6-main-side-continuous v4-pitch-motion v5-wired-ws-integrated \
               hand-detachable-journal; do
  (cd "$root/outputs/solidcraft-220-$package" && sha256sum --quiet --strict -c SHA256SUMS)
done
if [[ "$1" = --verify ]]; then
  exit 0
fi

[[ "$(hostname)" = pop-os ]]
rg -q 'pop-os' ~/.agents/remote-work/POLICY.md
mkdir -p "$runtime"/{tmp,config,cache,state,data,replayed}
export TMPDIR="$runtime/tmp" XDG_CONFIG_HOME="$runtime/config" XDG_CACHE_HOME="$runtime/cache"
export XDG_STATE_HOME="$runtime/state" XDG_DATA_HOME="$runtime/data"
model="$own/internal/Ø220-Ball.sc"
receipts="$runtime/replayed"
native() { timeout -k 5s 680s python3 -B "$own/$1" "${@:2}"; }
occt() (
    export PYTHONHOME="$root/reports/v9-resume/deps/squashfs-root/usr"
    export PYTHONPATH="$PYTHONHOME/lib"
    timeout -k 5s 480s bwrap --ro-bind / / --proc /proc --dev /dev --bind "$runtime" "$runtime" \
      --chdir "$runtime" --die-with-parent "$PYTHONHOME/bin/python" -B "$own/$1" "${@:2}"
)

native parity.py "$model" "$receipts/geometry-control-parity.json" "$own/source-map.json"
native replay.py config "$model" "$receipts" "$own/source-map.json"
for phase in A B C D E F G H bay; do
  native replay.py phase "$model" "$receipts" "$phase"
done
native service_controls.py "$model" "$receipts/selected-service-positive-controls.json"
native focused_native.py switch "$model" "$receipts/native-switch.json"
native focused_native.py fixed "$model" "$receipts/native-fixed.json"
for group in main-side pitch mini hand-left hand-right; do
  native changed_peers.py "$model" "$receipts/changed-peers-$group.json" "$group"
done
occt focused_occt.py left "$model" "$receipts/left-hand-occt.json"
occt focused_occt.py anchor "$model" "$receipts/left-anchor-escort.json"
occt mini_connected.py "$model" "$receipts/mini560-connected-repark.json"
occt ws_continuous.py "$model" "$receipts/ws-continuous-strike.json"
occt ws_housing_trial.py "$model" "$receipts/ws-housing-pocket-trial.json"
native whole_traversal.py "$model" "$own/source-map.json" "$receipts/whole-traversal-33-mm.json"
python3 -B "$own/verify_replay.py" "$receipts"
