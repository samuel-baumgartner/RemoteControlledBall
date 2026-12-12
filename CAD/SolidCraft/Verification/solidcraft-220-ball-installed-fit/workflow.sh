#!/usr/bin/env bash
set -euo pipefail

fit_root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd -P)"
export FIT_PKG="$fit_root/outputs/solidcraft-220-ball-installed-fit"
cd "$FIT_PKG"
source "$fit_root/outputs/solidcraft-220-ball-service-closure/setup.sh"
export cad_root
export -f native occt
jobs="${SC_FIT_JOBS:-5}"
[[ "$jobs" =~ ^[1-9][0-9]*$ ]]
mkdir -p "$SC_RUNTIME/audit-geometry"

scopes() {
    python3 -B - "$SC_RUNTIME" "$1" <<'PY'
from pathlib import Path
import json
import sys
p,k=sys.argv[1:]
for t in json.loads((Path(p)/f"{k}-scopes.json").read_text())["tasks"]:
    print(t["tag"])
PY
}

exact_scopes() {
    local kind="$1"
    scopes "$kind" | xargs -r -P "$jobs" -I '{}' bash -c '
        set -e
        tag=$1
        kind=${tag%%-*}
        if [[ ! -s "$SC_RUNTIME/$tag.json" ]]; then
            native "$FIT_PKG/export_operands.py" "$tag" >"$SC_RUNTIME/$tag.log" 2>&1
        fi
        if [[ "$kind" == shell ]]; then
            occt "$FIT_PKG/shell_fit.py" "$tag" "$SC_RUNTIME/audit-geometry" >"$SC_RUNTIME/$tag-occt.log" 2>&1
            occt "$FIT_PKG/shell_annular.py" "$tag" "$SC_RUNTIME/audit-geometry" >"$SC_RUNTIME/$tag-annular.log" 2>&1
        else
            occt "$FIT_PKG/pair_exact.py" "$kind" "$tag" "$SC_RUNTIME/audit-geometry" >"$SC_RUNTIME/$tag-occt.log" 2>&1
        fi
    ' bash '{}'
}

poses() {
    python3 -B "$FIT_PKG/pose_readback.py" plan
    python3 -B - "$SC_RUNTIME/positive-poses-plan.json" <<'PY' | xargs -r -P "$jobs" -I '{}' bash -c 'native "$FIT_PKG/pose_readback.py" "$1" >"$SC_RUNTIME/witness-${1//:/-}.log" 2>&1' bash '{}'
import json
import sys
print(*json.load(open(sys.argv[1])),sep="\n")
PY
}

mode="${1:-full}"
if [[ "$mode" == full ]]; then
    native "$FIT_PKG/current.py" >"$SC_RUNTIME/native.log" 2>&1 &
    full_pid=$!
    trap 'status=$?; wait "$full_pid" || true; exit "$status"' EXIT
    native "$FIT_PKG/export_operands.py" interfaces >"$SC_RUNTIME/interfaces.log" 2>&1
    occt "$FIT_PKG/screw_sections.py" >"$SC_RUNTIME/interfaces-exact.log" 2>&1
    occt "$FIT_PKG/pilot_trials.py" "$SC_RUNTIME/audit-geometry" >"$SC_RUNTIME/pilot-trials.log" 2>&1
    printf '%s\n' B D | xargs -P 2 -I '{}' bash -c 'native "$FIT_PKG/service_screws.py" "$1" >"$SC_RUNTIME/service-$1.log" 2>&1' bash '{}'
    occt "$FIT_PKG/service_geometry.py" "$SC_RUNTIME/audit-geometry" >"$SC_RUNTIME/service-exact.log" 2>&1
    wait "$full_pid"
    trap - EXIT
    python3 -B "$FIT_PKG/census.py"
    python3 -B "$FIT_PKG/schedule.py" shell garm moving supplement
fi

if [[ "$mode" == full || "$mode" == seal-scratch ]]; then
    # Produce the exact V2 shell before any parallel queries need it.
    occt -c 'import os,sys;sys.path.insert(0,os.environ["FIT_PKG"]);from geometry_check import right_shell; right_shell()' >"$SC_RUNTIME/shell-recovery.log" 2>&1
    exact_scopes shell &
    shells_pid=$!
    exact_scopes garm &
    garm_pid=$!
    exact_scopes moving &
    moving_pid=$!
    scope_status=0
    wait "$shells_pid" || scope_status=$?
    wait "$garm_pid" || scope_status=$?
    wait "$moving_pid" || scope_status=$?
    (( scope_status == 0 )) || exit "$scope_status"
    poses
fi

if [[ "$mode" == poses-only ]]; then
    poses
fi
