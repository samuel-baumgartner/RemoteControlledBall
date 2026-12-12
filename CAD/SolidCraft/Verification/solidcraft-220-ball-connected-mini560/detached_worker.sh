#!/usr/bin/env bash
set -euo pipefail
own="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
export SC_RUNTIME="$1"
mode="$2"
archive="$own/internal/Ø220-Ball.sc"
inputs="$own/replay-inputs.sha256"
if [[ "$mode" == --collect ]]; then
    archive="$SC_RUNTIME/candidate.sc"
    inputs="$SC_RUNTIME/replay-inputs.sha256"
fi
started="$(date --iso-8601=seconds)"
record() {
    local rc="$?"
    trap - EXIT
    python3 -B - "$SC_RUNTIME" "$rc" "$started" "$archive" "$inputs" "$mode" <<'PY'
from datetime import datetime
from hashlib import file_digest
import json
from pathlib import Path
from socket import gethostname
import sys
scratch,rc,start,archive,inputs,mode=sys.argv[1:]
scratch=Path(scratch)
def sha(path):
    path=Path(path)
    if not path.is_file():
        return None
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()
files=("handoff-native.json","handoff-exact.json","native-replay.json","exact-replay.json","rebuilt-source-map.json")
receipt={"host":gethostname(),"mode":"--replay","replay_entry":mode,"started":start,
         "finished":datetime.now().astimezone().isoformat(timespec="seconds"),
         "exit_status":int(rc),"archive_sha256":sha(archive),
         "verified_replay_inputs_sha256":sha(inputs),
         "log_sha256":sha(scratch/"replay.log"),
         "receipt_sha256":{name:sha(scratch/name) for name in files if (scratch/name).is_file()}}
tmp=scratch/"exit.writing"
tmp.write_text(json.dumps(receipt,indent=2)+"\n")
tmp.replace(scratch/"exit.json")
PY
    exit "$rc"
}
trap record EXIT
trap 'exit 143' TERM
trap 'exit 130' INT
exec >"$SC_RUNTIME/replay.log" 2>&1
if [[ "$mode" == --collect ]]; then
    cd "$own"
    source ../solidcraft-220-ball-service-closure/setup.sh
    native "$own/build.py" "$archive" "$SC_RUNTIME/source-map.json"
    sha256sum build.py context.py detached.sh detached_worker.sh handoff_exact.py handoff_native.py \
        ledger.py pose.py replay_exact.py replay_native.py run.sh source-inputs.sha256 > "$inputs"
fi
"$own/run.sh" "$mode"
