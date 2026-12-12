#!/usr/bin/env bash
set -euo pipefail
own="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
[[ $# = 1 && ( "$1" == --replay || "$1" == --collect ) ]]
[[ "$(hostname -s)" == pop-os ]]
cat "$HOME/.agents/remote-work/POLICY.md" >/dev/null
scratch="$(mktemp -d /tmp/rcball-supported-detached.XXXXXXXX)"
nohup setsid "$own/detached_worker.sh" "$scratch" "$1" </dev/null >"$scratch/worker.log" 2>&1 &
printf '%s\n' "$scratch"
