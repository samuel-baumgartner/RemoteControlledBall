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
    python3 -B - "$scratch" "$rc" "$started" "$mode" "$own" <<'PY'
from datetime import datetime
from hashlib import file_digest
from pathlib import Path
import json
import socket
import sys
scratch,rc,start,mode,own=sys.argv[1:]
folder=Path(scratch)
def sha(path):
    with path.open("rb") as source:
        return file_digest(source,"sha256").hexdigest()
row={"host":socket.gethostname(),"mode":mode,"start":start,
     "finish":datetime.now().astimezone().isoformat(timespec="seconds"),
     "exit_status":int(rc),"log_sha256":sha(folder/"replay.log"),
     "archive_sha256":sha(Path(own)/"internal/Ø220-Ball.sc")}
manifest=Path(own)/"SHA256SUMS"
if manifest.is_file():
    row["verified_manifest_sha256"]=sha(manifest)
target=folder/"exit.json"
temp=target.with_suffix(".writing")
temp.write_text(json.dumps(row,indent=2)+"\n")
temp.replace(target)
PY
    exit "$rc"
}
trap record EXIT
trap 'exit 143' TERM
trap 'exit 130' INT
exec >"$scratch/replay.log" 2>&1
printf 'Detached scratch %s\n' "$scratch"
"$own/run.sh" "$mode"
