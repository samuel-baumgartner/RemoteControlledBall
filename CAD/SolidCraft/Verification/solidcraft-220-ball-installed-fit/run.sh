#!/usr/bin/env bash
set -euo pipefail

own="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
root="$(realpath "$own/../..")"
base="$root/outputs/solidcraft-220-ball-removable-supports"
old="$root/outputs/solidcraft-220-close-installed-peers"
[[ $# == 1 && ( "$1" == --verify || "$1" == --replay ) ]] || {
    printf 'Usage %s --verify|--replay\n' "$0" >&2
    exit 2
}
cli="$(cat "$HOME/.local/opt/solidcraft-rcball/cli.path")"
[[ "$("$cli" --version)" == 'solidcraft-cli 0.51.2' ]]
printf '%s  %s\n' \
    1462ae60eb423f96fc6a63852dd8c1e8e0155b3d3254a2e20ac63f948c4fb590 "$base/internal/Ø220-Ball.sc" \
    592748b747e3e8250c42f7289d8d59ab96ed01be959a364acff16a0c2b5eccf8 "$base/SHA256SUMS" |
    sha256sum --strict --quiet -c -
"$base/run.sh" --verify
"$old/run.sh" --verify
(cd "$root" && sha256sum --strict --quiet -c "$own/inputs.sha256")
cd "$own"
sha256sum --strict --quiet -c SHA256SUMS
cmp -s "$base/internal/Ø220-Ball.sc" "$own/internal/Ø220-Ball.sc"
[[ "$(find internal -type f -name '*.sc' -printf '%f\n')" == Ø220-Ball.sc ]]
printf '%s\n' 'Installed archive, inherited evidence, exact audit, and runtime verified.'
[[ "$1" == --replay ]] || exit 0

[[ "$(hostname -s)" == pop-os ]]
cat "$HOME/.agents/remote-work/POLICY.md" >/dev/null
export SC_RUNTIME
SC_RUNTIME="$(mktemp -d /tmp/rcball-installed-fit-replay.XXXXXXXX)"
finish() {
    local status=$?
    if (( status == 0 )); then
        rm -rf -- "$SC_RUNTIME"
    else
        printf 'Replay scratch retained at %s\n' "$SC_RUNTIME" >&2
    fi
}
trap finish EXIT
trap 'exit 143' TERM
trap 'exit 130' INT
printf 'Clean scratch %s\n' "$SC_RUNTIME"
"$own/workflow.sh" full
source "$root/outputs/solidcraft-220-ball-service-closure/setup.sh"
python3 -B "$own/reconcile.py" "$SC_RUNTIME/replay-package"
occt "$own/replay_compare.py" "$SC_RUNTIME/replay-package"
printf '%s\n' 'Clean current installed-fit replay passed.'
