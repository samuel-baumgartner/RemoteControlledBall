#!/usr/bin/env bash
set -euo pipefail
own="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
root="$(realpath "$own/../..")"
base="$root/outputs/solidcraft-220-ball-service-closure"
dual="$root/outputs/solidcraft-220-ball-dual-path"
integrated="$root/outputs/solidcraft-220-ball-integrated"
source_model="$dual/internal/Ø220-Ball.sc"
candidate="$own/internal/Ø220-Ball.sc"
cd "$own"
[[ $# = 1 && ( "$1" == --verify || "$1" == --replay ) ]] || {
    printf 'Usage: %s --verify|--replay\n' "$0" >&2
    exit 2
}
export PYTHONDONTWRITEBYTECODE=1
cli="$(cat "$HOME/.local/opt/solidcraft-rcball/cli.path")"
[[ "$("$cli" --version)" = 'solidcraft-cli 0.51.2' ]]
cli_sha="$(awk '$2=="CLI" {print $1}' runtime.sha256)"
printf '%s  %s\n' "$cli_sha" "$cli" | sha256sum --strict --quiet -c -
sed '/  CLI$/d' runtime.sha256 | ( cd "$root/reports/v9-resume/deps/squashfs-root/usr" && sha256sum --strict --quiet -c - )
printf '%s  %s\n' 6c6e1707cfeb6113492d389c2c5df8e5044ce59f46a378c9f5e7c1e89b8fe4f5 "$source_model" \
    71c1920904716417f360623f99fe41b9f5cf8f384906c7501170f16206b6b816 "$dual/SHA256SUMS" |
    sha256sum --strict --quiet -c -
(cd "$dual" && ./run.sh --verify)
(cd "$root" && sha256sum --strict --quiet -c "$own/inputs.sha256")
sha256sum --strict --quiet -c SHA256SUMS
[[ "$(find internal -type f -name '*.sc' -printf '%f\n')" == Ø220-Ball.sc ]]
printf '%s\n' 'Candidate, source archive, exact operands and CAD runtime verified.'
[[ "$1" = --replay ]] || exit 0

[[ "$(hostname -s)" == pop-os ]]
remote-work policy >/dev/null
SC_RUNTIME="$(mktemp -d /tmp/rcball-removable-replay.XXXXXXXX)"
trap 'rm -rf -- "$SC_RUNTIME"' EXIT
source "$base/setup.sh"
r="$SC_RUNTIME/results"
mkdir -p "$r/geometry"
cp "$base/receipts/source-stage-entry-inventory.json" "$SC_RUNTIME/inventory.json"

native "$own/build.py" build "$source_model" "$SC_RUNTIME/rebuilt.sc"
cmp -s "$candidate" "$SC_RUNTIME/rebuilt.sc"
native "$own/build.py" verify "$source_model" "$candidate" "$r/native-anchor.json"
native "$base/candidate_readback.py" "$candidate" "$own/source-map.json" "$base/receipts/HandL-anchor-clearance.json" "$r/native-modes.json"
native "$base/candidate_full.py" "$candidate" "$r/native-modes.json" "$r/full-standalone.json"
native "$integrated/replay.py" phase "$candidate" "$r" G
native "$integrated/replay.py" phase "$candidate" "$r" H

native "$base/native_geometry.py" transfer "$integrated/internal/Ø220-Ball.sc"
native "$own/transfer.py" padded "$source_model"
native "$own/transfer.py" hand "$source_model"
native "$own/transfer.py" witnesses "$source_model"
occt "$own/hand_exit.py" "$source_model" "$r/geometry" "$r"
occt "$own/mini_trial.py" "$source_model" "$r/geometry" "$r"
occt "$own/installed.py" "$source_model" "$candidate" "$r/installed-witnesses.json" "$r/geometry"
occt "$own/replay_check.py" "$own" "$r"
printf '%s\n' 'Clean native reopen, stage reversal and exact witness replay passed.'
