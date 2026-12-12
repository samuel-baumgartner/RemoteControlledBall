#!/usr/bin/env bash
set -euo pipefail

own="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
root="$(realpath "$own/../..")"
case "${1:-}" in
    --verify|-verify|--replay) ;;
    *) printf 'Usage: %s --verify|--replay\n' "$0" >&2; exit 2 ;;
esac
[[ $# -eq 1 ]]
cd "$own"
(cd "$root" && sha256sum --strict --quiet -c "$own/inputs.sha256")
sha256sum --strict --quiet -c SHA256SUMS
python3 -B "$own/verify.py" "$own"
printf '%s\n' 'Verified pinned HandL source, evidence manifest and release-order ledger.'
[[ "$1" == --replay ]] || exit 0

[[ "$(hostname -s)" == pop-os ]]
cat "$HOME/.agents/remote-work/POLICY.md" >/dev/null
cli="$(cat "$HOME/.local/opt/solidcraft-rcball/cli.path")"
printf '%s  %s\n' a2d30d0dcf23e10d7f0bf9f0cf56915ffc30317cfbbaf36ce46211747cf6603a "$cli" |
    sha256sum --strict --quiet -c -
[[ "$("$cli" --version)" == 'solidcraft-cli 0.51.2' ]]

export SC_RUNTIME
SC_RUNTIME="$(mktemp -d /tmp/rcball-handl-order.XXXXXXXX)"
trap 'rc=$?; if (( rc == 0 )); then rm -rf -- "$SC_RUNTIME"; else printf "Replay scratch retained at %s\n" "$SC_RUNTIME" >&2; fi' EXIT
printf 'Private replay scratch %s\n' "$SC_RUNTIME"
source "$own/../solidcraft-220-ball-service-closure/setup.sh"
mkdir -p "$SC_RUNTIME/results/receipts"
set +e
native "$own/native_stage.py" 2>&1 | tee "$SC_RUNTIME/native.log"
status="${PIPESTATUS[0]}"
set -e
if (( status != 0 )); then
    printf 'SolidCraft native stage exited %s. See %s and native JSON-RPC traces.\n' "$status" "$SC_RUNTIME/native.log" >&2
    exit "$status"
fi
cp "$SC_RUNTIME/native.json" "$SC_RUNTIME/results/receipts/HandL-native-stage.json"
export PYTHONHOME="$cad_root" PYTHONPATH="$cad_root/lib"
set +e
timeout -k 5s 1500s bwrap --ro-bind / / --proc /proc --dev /dev --bind "$SC_RUNTIME" "$SC_RUNTIME"     --chdir "$SC_RUNTIME" --die-with-parent "$cad_root/bin/python" -B     "$own/exact_stage.py" "$SC_RUNTIME/results" 2>&1 | tee "$SC_RUNTIME/exact.log"
status="${PIPESTATUS[0]}"
set -e
unset PYTHONHOME PYTHONPATH
if (( status != 0 )); then
    printf 'Scoped OCCT stage exited %s. See %s and partial receipts.\n' "$status" "$SC_RUNTIME/exact.log" >&2
    exit "$status"
fi
python3 -B "$own/verify.py" "$own" "$SC_RUNTIME/results"
printf '%s\n' 'Scoped native and OCCT replay matched the sealed evidence.'
