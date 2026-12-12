#!/usr/bin/env bash
set -euo pipefail

own="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
root="$(realpath "$own/../..")"
base="$root/outputs/solidcraft-220-ball-service-closure"
integrated="$root/outputs/solidcraft-220-ball-integrated"
source_model="$base/internal/Ø220-Ball.sc"
candidate="$own/internal/Ø220-Ball.sc"
cd "$own"
[[ $# = 1 && ( "$1" == --verify || "$1" == --replay ) ]] || {
    printf 'Usage: %s --verify|--replay\n' "$0" >&2
    exit 2
}
export PYTHONDONTWRITEBYTECODE=1
cli="$(cat "$HOME/.local/opt/solidcraft-rcball/cli.path")"
[[ "$("$cli" --version)" = 'solidcraft-cli 0.51.2' ]]
printf '%s  %s\n' df6a5ed085dc9e08b197fc7a1a3fafc2ba24567ddf3846b85c9cd8bbf9c00c79 "$source_model" |
    sha256sum --strict --quiet -c -
(cd "$base" && sha256sum --strict --quiet -c SHA256SUMS && ./run.sh --verify)
sha256sum --strict --quiet -c SHA256SUMS
(cd "$root" && sha256sum --strict --quiet -c "$own/inputs.sha256")
[[ "$(find internal -type f -name '*.sc' -printf '%f\n')" == Ø220-Ball.sc ]]
printf '%s\n' 'Dual-path archive, receipts and pinned source files verified.'
[[ "$1" = --replay ]] || exit 0

[[ "$(hostname -s)" == pop-os ]]
remote-work policy >/dev/null
SC_RUNTIME="$(mktemp -d /tmp/rcball-220-dual-path-replay.XXXXXXXX)"
trap 'rm -rf -- "$SC_RUNTIME"' EXIT
source "$base/setup.sh"
r="$SC_RUNTIME/results"
mkdir -p "$r/hand" "$r/wire"
cp -- "$base/receipts/source-stage-entry-inventory.json" "$SC_RUNTIME/inventory.json"

printf '%s\n' 'Reopening and exercising the three native rows'
native "$own/reserve.py" build "$source_model" "$SC_RUNTIME/rebuilt.sc"
cmp -s -- "$candidate" "$SC_RUNTIME/rebuilt.sc"
native "$own/reserve.py" verify "$source_model" "$candidate" "$r/reserve-native.json"
native "$base/candidate_readback.py" "$candidate" "$own/source-map.json" "$base/receipts/HandL-anchor-clearance.json" "$r/native-modes.json"
native "$base/candidate_full.py" "$candidate" "$r/native-modes.json" "$r/full-standalone.json"
native "$integrated/replay.py" phase "$candidate" "$r" G
native "$integrated/replay.py" phase "$candidate" "$r" H

printf '%s\n' 'Binding native stage peers and replaying exact CAD in sequence'
native "$base/native_geometry.py" transfer "$integrated/internal/Ø220-Ball.sc"
native "$own/stage.py" hand "$source_model"
native "$own/stage.py" padding "$source_model"
native "$base/reserve_native.py" "$integrated/internal/Ø220-Ball.sc" "$r/reserve-cover.json"
occt "$own/stow_exact.py" "$candidate" "$r/reserve-exact.json"
occt "$own/hand.py" "$source_model" "$r/hand"
occt "$own/hand_trials.py" "$source_model" "$r/hand"
occt "$own/wire.py" "$source_model" "$r/wire"
occt "$own/park.py" "$source_model" "$r/wire"
native "$own/receipt_check.py" "$own/receipts" "$r"
printf '%s\n' 'Sequential native and exact CAD replay passed.'
