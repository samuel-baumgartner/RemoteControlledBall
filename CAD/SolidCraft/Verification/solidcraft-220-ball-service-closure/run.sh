#!/usr/bin/env bash
set -euo pipefail
own="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
root="$(realpath "$own/../..")"
cd "$own"
[[ $# = 1 && ( "$1" == --verify || "$1" == --replay ) ]] || {
    printf 'Usage: %s --verify|--replay\n' "$0" >&2
    exit 2
}
export PYTHONDONTWRITEBYTECODE=1
cli="$(cat "$HOME/.local/opt/solidcraft-rcball/cli.path")"
printf '%s  %s\n' a2d30d0dcf23e10d7f0bf9f0cf56915ffc30317cfbbaf36ce46211747cf6603a "$cli" |
    sha256sum --strict --quiet -c -
[[ "$("$cli" --version)" = 'solidcraft-cli 0.51.2' ]]
sha256sum --strict --quiet -c SHA256SUMS
(
    cd "$root"
    sha256sum --strict --quiet -c "$own/inputs.sha256" \
        -c outputs/motor-62-220mm-output-coupling/runtime.sha256
)
for name in solidcraft-220-ball-integrated solidcraft-220-close-hand-operation \
    solidcraft-220-close-mini560-service motor-62-220mm-main-hand-bench-release \
    motor-62-220mm-right-drive-completion motor-62-220mm-left-pitch-cartridge; do
    (cd "$root/outputs/$name" && sha256sum --strict --quiet -c SHA256SUMS && ./run.sh --verify >/dev/null)
done
printf '%s\n' 'Candidate bytes, source inputs, and SolidCraft 0.51.2 verified.'
[[ "$1" = --replay ]] || exit 0

[[ "$(hostname -s)" = pop-os ]]
cat "$HOME/.agents/remote-work/POLICY.md" >/dev/null
SC_RUNTIME="$(mktemp -d /tmp/rcball-220-closure-replay.XXXXXXXX)"
trap 'rm -rf -- "$SC_RUNTIME"' EXIT
source ./setup.sh
pre="$root/outputs/solidcraft-220-ball-integrated"
baseline="$pre/internal/Ø220-Ball.sc"
candidate="$own/internal/Ø220-Ball.sc"
scratch="$SC_RUNTIME/replayed"
mkdir "$scratch"
cp -- receipts/source-stage-entry-inventory.json "$SC_RUNTIME/inventory.json"

# One CAD kernel at a time. Reopen exact relevant placements from the
# unchanged source and use the sealed full-assembly bounds for exclusion.
native native_geometry.py transfer "$baseline"
occt "$own/anchor.py" "$baseline" "$scratch/HandL-anchor-clearance.json"
occt "$own/topology.py" "$baseline" "$scratch/HandL-grounding-topology.json"
occt "$own/exact_left.py" "$baseline" "$scratch/HandL-supported-packet.json"
occt "$own/exact_mini.py" "$baseline" "$scratch/Mini560-short-exits.json"
native build_candidate.py map "$baseline" "$candidate" "$scratch/source-map.json" true
native candidate_readback.py "$candidate" "$scratch/source-map.json" "$scratch/HandL-anchor-clearance.json" "$scratch/native-modes.json"
occt "$own/confirm_anchor.py" "$candidate" "$baseline" "$scratch/native-anchor-exact.json"
occt "$own/exact_ws.py" "$baseline" "$candidate" "$scratch/WS-switch-guides.json"
native bind_records.py "$candidate" "$scratch/stage-controls.json"
native "$pre/service_controls.py" "$candidate" "$scratch/selected-service-positive-controls.json"
native "$pre/replay.py" phase "$candidate" "$scratch" G
native "$pre/replay.py" phase "$candidate" "$scratch" H
occt "$own/bridge_trial.py" "$baseline" "$scratch/HandL-grounding-topology.json" "$scratch/HandL-keyed-bridge-trial.json"
native reserve_native.py "$baseline" "$scratch/Mini560-B-reserve-installed.json"
occt "$own/mini_reserve.py" "$baseline" "$scratch/Mini560-B-reserve-installed.json" "$scratch/Mini560-B-reserve-trial.json"
native candidate_full.py "$candidate" "$scratch/native-modes.json" "$scratch/full-standalone.json"
native verify_replay.py "$scratch"
