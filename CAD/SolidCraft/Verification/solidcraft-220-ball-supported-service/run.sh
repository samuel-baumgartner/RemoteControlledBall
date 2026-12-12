#!/usr/bin/env bash
set -euo pipefail
own="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
root="$(realpath "$own/../..")"
base="$root/outputs/solidcraft-220-ball-service-closure"
stock="$root/outputs/solidcraft-220-ball-removable-supports"
fit="$root/outputs/solidcraft-220-ball-installed-fit"
arm="$root/outputs/solidcraft-220-ball-arm-interference"
integrated="$root/outputs/solidcraft-220-ball-integrated"
archive="$own/internal/Ø220-Ball.sc"
cd "$own"
[[ $# == 1 && ( "$1" == --verify || "$1" == --replay || "$1" == --collect ) ]] || {
    printf 'Usage: %s --verify|--replay|--collect\n' "$0" >&2
    exit 2
}
cli="$(cat "$HOME/.local/opt/solidcraft-rcball/cli.path")"
[[ "$("$cli" --version)" == 'solidcraft-cli 0.51.2' ]]
printf '%s  %s\n' \
    1462ae60eb423f96fc6a63852dd8c1e8e0155b3d3254a2e20ac63f948c4fb590 "$archive" \
    592748b747e3e8250c42f7289d8d59ab96ed01be959a364acff16a0c2b5eccf8 "$stock/SHA256SUMS" \
    9efa807b7baa6a91ac5ac17ab2cbfc8d6456c62cc27a16f459a3183a95b62ad0 "$fit/SHA256SUMS" \
    d00c70b99f03ff6cbf699a4aa566f7b2683da6b3e3075079bf8dbeae8aa30d7b "$arm/SHA256SUMS" |
    sha256sum --strict --quiet -c -
# The arm verifier calls the installed-fit verifier, which calls removable-supports.
"$arm/run.sh" --verify
(cd "$root" && sha256sum --strict --quiet -c "$own/inputs.sha256")
python3 -B "$own/bindings.py"
if [[ "$1" != --collect ]]; then
    sha256sum --strict --quiet -c SHA256SUMS
fi
[[ "$(find . -type f -name '*.sc' -printf '%P\n')" == internal/Ø220-Ball.sc ]]
printf '%s\n' 'Supported-service archive, runtime and inputs verified.'
[[ "$1" != --verify ]] || exit 0

[[ "$(hostname -s)" == pop-os ]]
cat "$HOME/.agents/remote-work/POLICY.md" >/dev/null
export SC_RUNTIME
if [[ -z "${SC_RUNTIME:-}" ]]; then
    SC_RUNTIME="$(mktemp -d /tmp/rcball-supported-replay.XXXXXXXX)"
    trap 'rc=$?; if (( rc == 0 )); then rm -rf -- "$SC_RUNTIME"; else printf "Replay scratch retained at %s\n" "$SC_RUNTIME" >&2; fi' EXIT
fi
printf 'Private replay scratch %s\n' "$SC_RUNTIME"
source "$base/setup.sh"
occt() (
    export PYTHONHOME="$cad_root" PYTHONPATH="$cad_root/lib"
    timeout -k 5s 1500s bwrap --ro-bind / / --proc /proc --dev /dev --bind "$SC_RUNTIME" "$SC_RUNTIME" \
        --chdir "$SC_RUNTIME" --die-with-parent "$cad_root/bin/python" -B "$@"
)
r="$SC_RUNTIME/results"
mkdir -p "$r/geometry"
python3 -B "$own/bindings.py" "$r/bindings.json"
native "$base/candidate_readback.py" "$archive" "$stock/source-map.json" \
    "$base/receipts/HandL-anchor-clearance.json" "$r/native-modes.json"
native "$base/candidate_full.py" "$archive" "$r/native-modes.json" "$r/full-standalone.json"
native "$integrated/replay.py" phase "$archive" "$r" G
native "$integrated/replay.py" phase "$archive" "$r" H
"$own/prepare.sh"
occt "$own/lane_family.py" "$archive" "$r/Mini560-lanes.json"
occt "$own/lane_exact.py" "$archive" "$r/Mini560-lanes.json" "$r/Mini560-lanes-exact.json" "$r/geometry"
occt "$own/park_support.py" "$archive" "$r/Mini560-lanes.json" "$r/geometry" "$r/Mini560-park-support.json"
native "$own/hand_source.py" "$archive"
cp "$SC_RUNTIME/hand-source.json" "$r/HandL-native-operands.json"
occt "$own/hand_packet.py" "$archive" "$r/geometry" "$r/HandL-packet.json"
occt "$own/continuous.py" "$archive" "$r/Mini560-lanes.json" "$r/Mini560-continuous.json"
collect=no
[[ "$1" != --collect ]] || collect=yes
occt "$own/compare.py" "$r" "$collect"
printf '%s\n' 'Completed grouped supported-service measurements, closed native replay and receipt comparison.'
