#!/usr/bin/env bash
set -euo pipefail
own="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
[[ $# == 1 && ( "$1" == --replay || "$1" == --collect ) ]]
[[ "$(hostname -s)" == pop-os ]]
cat "$HOME/.agents/remote-work/POLICY.md" >/dev/null
scratch="$(mktemp -d /tmp/rcball-connected-detached.XXXXXXXX)"
python3 -B - "$own" "$scratch" "$1" <<'PY'
from pathlib import Path
from subprocess import DEVNULL, Popen
import sys
own,scratch,mode=sys.argv[1:]
with Path(scratch,"launcher.log").open("wb") as log:
    worker=Popen([str(Path(own,"detached_worker.sh")),scratch,mode],
                 stdin=DEVNULL,stdout=log,stderr=log,start_new_session=True)
Path(scratch,"pid").write_text(f"{worker.pid}\n")
print(scratch)
PY
