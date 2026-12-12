#!/usr/bin/env bash
# Start a replay owned by the pop-os user service manager.
set -euo pipefail
own="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
[[ "$(hostname -s)" == pop-os ]]
cat "$HOME/.agents/remote-work/POLICY.md" >/dev/null
scratch="$(mktemp -d /tmp/rcball-arm-clean.XXXXXXXX)"
receipt="$scratch/exit.json"
job="rcball-arm-${scratch##*.}"
systemd-run --user --quiet --collect --unit="$job" --property=RuntimeMaxSec=45min     /bin/bash "$own/detached_worker.sh" "$scratch" "${1:---replay}"
printf '%s\n' "Unit $job" "Log $scratch/replay.log" "Exit receipt $receipt"
