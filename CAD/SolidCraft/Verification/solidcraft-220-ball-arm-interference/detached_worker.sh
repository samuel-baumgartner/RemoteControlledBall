#!/usr/bin/env bash
set -euo pipefail
own="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
scratch="$1"
mode="$2"
export SC_RUNTIME="$scratch"
started="$(date --iso-8601=seconds)"
record() {
    local rc="$?"
    trap - EXIT
    python3 -B - "$scratch" "$rc" "$started" "$mode" <<'PY'
from datetime import datetime
from hashlib import file_digest
from pathlib import Path
import json
import socket
import sys
scratch,rc,start,mode=sys.argv[1:]
folder = Path(scratch)
with (folder/"replay.log").open("rb") as source:
    sha = file_digest(source,"sha256").hexdigest()
data = {"host":socket.gethostname(),"mode":mode,"start":start,
        "finish":datetime.now().astimezone().isoformat(timespec="seconds"),
        "exit_status":int(rc),"log_sha256":sha}
target = folder/"exit.json"
temp = target.with_suffix(".writing")
temp.write_text(json.dumps(data,indent=2)+"\n")
temp.replace(target)
PY
    exit "$rc"
}
trap record EXIT
trap 'exit 143' TERM
trap 'exit 130' INT
exec >"$scratch/replay.log" 2>&1
printf 'Clean scratch %s\n' "$scratch"
if [[ "$mode" == --collect ]]; then
    "$own/scope.sh"
else
    "$own/run.sh" --replay
fi
