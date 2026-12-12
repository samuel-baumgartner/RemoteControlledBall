#!/usr/bin/env bash
set -euo pipefail
own="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
root="$(realpath "$own/../..")"
fit="$root/outputs/solidcraft-220-ball-installed-fit"
[[ $# == 1 && ( "$1" == --verify || "$1" == --replay ) ]] || {
    printf 'Usage %s --verify|--replay\n' "$0" >&2
    exit 2
}
cli="$(cat "$HOME/.local/opt/solidcraft-rcball/cli.path")"
[[ "$("$cli" --version)" == 'solidcraft-cli 0.51.2' ]]
printf '%s  %s\n' \
    1462ae60eb423f96fc6a63852dd8c1e8e0155b3d3254a2e20ac63f948c4fb590 "$fit/internal/Ø220-Ball.sc" \
    9efa807b7baa6a91ac5ac17ab2cbfc8d6456c62cc27a16f459a3183a95b62ad0 "$fit/SHA256SUMS" \
    f72d0920bd2d96ab507c8802d640bcc6e777cb3f792f858de93913d03db88186 "$fit/receipts/completed-clean-replay.json" |
    sha256sum --strict --quiet -c -
"$fit/run.sh" --verify
(cd "$root" && sha256sum --strict --quiet -c "$own/inputs.sha256")
cd "$own"
sha256sum --strict --quiet -c SHA256SUMS
cmp -s "$fit/internal/Ø220-Ball.sc" internal/Ø220-Ball.sc
[[ "$(find . -type f -name '*.sc' -printf '%P\n')" == internal/Ø220-Ball.sc ]]
printf '%s\n' 'Pinned source, exact archive parity, and arm interference delivery verified.'
[[ "$1" == --replay ]] || exit 0
[[ "$(hostname -s)" == pop-os ]]
cat "$HOME/.agents/remote-work/POLICY.md" >/dev/null
export SC_RUNTIME
if [[ -z "${SC_RUNTIME:-}" ]]; then
    SC_RUNTIME="$(mktemp -d /tmp/rcball-arm-replay.XXXXXXXX)"
    trap 'rc=$?; if (( rc == 0 )); then rm -rf -- "$SC_RUNTIME"; else printf "Replay scratch retained at %s\n" "$SC_RUNTIME" >&2; fi' EXIT
fi
printf 'Scoped replay scratch %s\n' "$SC_RUNTIME"
"$own/scope.sh"
source ../solidcraft-220-ball-service-closure/setup.sh
occt "$own/compare.py"
python3 -B "$own/assemble.py" "$SC_RUNTIME" "$SC_RUNTIME"
for name in source-map.json proof-ledger.json; do
    SC_RUNTIME="$SC_RUNTIME" python3 -B - "$own" "$name" <<'PY'
from pathlib import Path
import os
import sys
own,name=sys.argv[1:]
sys.path.insert(0,str(Path(own).parent/"solidcraft-220-ball-dual-path"))
from receipt_check import compare
a,b=Path(own)/name,Path(os.environ["SC_RUNTIME"])/name
from json import loads
compare(loads(a.read_text()),loads(b.read_text()),name)
PY
done
printf '%s\n' 'Detached scoped clean arm interference replay passed.'
