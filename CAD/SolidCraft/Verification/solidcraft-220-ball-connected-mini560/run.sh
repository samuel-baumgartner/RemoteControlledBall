#!/usr/bin/env bash
set -euo pipefail
own="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
root="$(realpath "$own/../..")"
base="$root/outputs/solidcraft-220-ball-supported-service"
archive="$own/internal/Ø220-Ball.sc"
source_map="$own/source-map.json"
inputs="$own/replay-inputs.sha256"
cd "$own"
[[ $# == 1 && ( "$1" == --verify || "$1" == --replay || "$1" == --collect ) ]]
if [[ "$1" == --collect ]]; then
    : "${SC_RUNTIME:?Use detached.sh --collect to stage and replay an unpublished archive}"
    archive="$SC_RUNTIME/candidate.sc"
    source_map="$SC_RUNTIME/source-map.json"
    inputs="$SC_RUNTIME/replay-inputs.sha256"
fi
[[ "$(hostname -s)" == pop-os ]]
cli="$(cat "$HOME/.local/opt/solidcraft-rcball/cli.path")"
[[ "$("$cli" --version)" == 'solidcraft-cli 0.51.2' ]]
printf '%s  %s\n' \
    1462ae60eb423f96fc6a63852dd8c1e8e0155b3d3254a2e20ac63f948c4fb590 "$base/internal/Ø220-Ball.sc" \
    1bce5a012c0b72ed48ed8159120c562af599e730958752c5a45fbe2df5fac15c "$base/SHA256SUMS" |
    sha256sum --strict --quiet -c -
"$base/run.sh" --verify
(cd "$root" && sha256sum --strict --quiet -c "$own/source-inputs.sha256")
(cd "$own" && sha256sum --strict --quiet -c "$inputs")
if [[ "$1" != --collect ]]; then
    sha256sum --strict --quiet -c SHA256SUMS
    [[ "$(find . -type f -name '*.sc' -printf '%P\n')" == internal/Ø220-Ball.sc ]]
    python3 -B "$own/ledger.py" --verify "$own"
fi
python3 -B - "$base" <<'PY'
from hashlib import file_digest
import json
from pathlib import Path
import sys
base=Path(sys.argv[1])
receipt=json.loads((base/"receipts/completed-clean-replay.json").read_text())
with (base/"receipts/clean-replay.log").open("rb") as stream:
    assert file_digest(stream,"sha256").hexdigest()==receipt["log_sha256"]
with (base/"internal/Ø220-Ball.sc").open("rb") as stream:
    assert file_digest(stream,"sha256").hexdigest()==receipt["archive_sha256"]
assert receipt["exit_status"]==0 and receipt["host"]=="pop-os" and receipt["mode"]=="--replay"
PY
printf '%s\n' 'Verified one editable archive, replay sources, sealed baseline and SolidCraft 0.51.2.'
[[ "$1" != --verify ]] || exit 0

cat "$HOME/.agents/remote-work/POLICY.md" >/dev/null
export SC_RUNTIME
if [[ -z "${SC_RUNTIME:-}" ]]; then
    SC_RUNTIME="$(mktemp -d /tmp/rcball-connected-replay.XXXXXXXX)"
fi
printf 'Replay scratch %s\n' "$SC_RUNTIME"
source "$root/outputs/solidcraft-220-ball-service-closure/setup.sh"
native() { timeout -k 5s 3600s python3 -B "$@"; }
native "$own/build.py" "$SC_RUNTIME/rebuilt.sc" "$SC_RUNTIME/rebuilt-source-map.json"
cmp -- "$archive" "$SC_RUNTIME/rebuilt.sc"
cmp -- "$source_map" "$SC_RUNTIME/rebuilt-source-map.json"
native "$own/handoff_native.py"
occt "$own/handoff_exact.py"
native "$own/replay_native.py" "$archive" "$source_map"
occt "$own/replay_exact.py" "$archive"
if [[ "$1" != --collect ]]; then
    python3 -B "$own/ledger.py" --compare "$own" "$SC_RUNTIME"
fi
for receipt in handoff-native.json handoff-exact.json native-replay.json exact-replay.json rebuilt-source-map.json; do
    [[ -s "$SC_RUNTIME/$receipt" ]]
done
(cd "$own" && sha256sum --strict --quiet -c "$inputs")
printf '%s\n' 'The native replay returned to Operating and all measured CAD checks completed.'
