#!/usr/bin/env bash
set -euo pipefail
own="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
cd "$own"
[[ "$(hostname -s)" == pop-os ]]
cat "$HOME/.agents/remote-work/POLICY.md" >/dev/null
source ../solidcraft-220-ball-service-closure/setup.sh
fit="$(realpath ../solidcraft-220-ball-installed-fit)"
export own fit cad_root
export -f native occt

arms() {
    native "$own/native_scope.py" export >"$SC_RUNTIME/neutral.log" 2>&1
    occt "$own/static_sections.py" >"$SC_RUNTIME/static.log" 2>&1
    occt "$own/relief_trials.py" >"$SC_RUNTIME/relief.log" 2>&1
    printf '%s\n' 281:756 756:963 789:1035 645:963 654:963 744:963 759:1035 768:963 810:1035 879:1035 882:1035 |
        xargs -r -P "${SC_ARM_JOBS:-3}" -I '{}' bash -ec '
            stem=${1/:/-}
            occt "$own/motion.py" sample "$1" >"$SC_RUNTIME/sample-$stem.log" 2>&1
            occt "$own/motion.py" finish "$1" >"$SC_RUNTIME/finish-$stem.log" 2>&1
            native "$own/native_case.py" "$1" >"$SC_RUNTIME/short-$stem.log" 2>&1
            occt "$own/working_travel.py" "$1" >"$SC_RUNTIME/travel-$stem.log" 2>&1
            printf "%s\n" "$1"
        ' bash '{}'
}

pilots() {
    mkdir -p "$SC_RUNTIME/trial-geometry"
    native "$fit/export_operands.py" interfaces >"$SC_RUNTIME/interfaces.log" 2>&1
    occt "$fit/screw_sections.py" >"$SC_RUNTIME/interfaces-exact.log" 2>&1
    occt "$fit/pilot_trials.py" "$SC_RUNTIME/trial-geometry" >"$SC_RUNTIME/pilot-trials.log" 2>&1
}

arms &
arms_pid=$!
pilots &
pilots_pid=$!
native "$own/native_scope.py" reopen >"$SC_RUNTIME/reopen.log" 2>&1 &
reopen_pid=$!
failed=0
wait "$arms_pid" || failed=$?
wait "$pilots_pid" || failed=$?
wait "$reopen_pid" || failed=$?
exit "$failed"
