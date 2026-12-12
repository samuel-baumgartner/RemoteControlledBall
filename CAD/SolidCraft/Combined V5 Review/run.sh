#!/usr/bin/env bash
set -euo pipefail
own="$(cd -- "$(dirname -- "$0")" && pwd -P)"
root="$(realpath "$own/../..")"
caller="$PWD"
mode="${1:---verify}"
if (($#)); then shift; fi
cd "$root"
v4="$root/outputs/solidcraft-220-v4-combined-service"
ws="$root/outputs/solidcraft-220-v4-ws-clearance"
pitch="$root/outputs/solidcraft-220-v4-pitch-motion"
model="$own/Ø220-Combined-V5-REVIEW.sc"
exterior="$own/Ø220-Combined-V5-EXTERIOR.sc"

verify() {
    (cd "$own" && sha256sum --strict --quiet -c SHA256SUMS)
    sha256sum --strict --quiet -c "$own/inputs.sha256"
    for package in "$v4" "$ws" "$pitch"; do
        (cd "$package" && sha256sum --strict --quiet -c SHA256SUMS)
    done
    export SOLIDCRAFT_CLI
    SOLIDCRAFT_CLI="$(cat "$HOME/.local/opt/solidcraft-rcball/cli.path")"
    printf '%s  %s\n' a2d30d0dcf23e10d7f0bf9f0cf56915ffc30317cfbbaf36ce46211747cf6603a "$SOLIDCRAFT_CLI" |
        sha256sum --strict --quiet -c -
    [[ "$("$SOLIDCRAFT_CLI" --version)" == 'solidcraft-cli 0.51.2' ]]
}
verify
if [[ $mode == --verify ]]; then
    [[ $# == 0 ]]
    printf 'V5 archives, receipts, V4 source manifests, direct input pins and SolidCraft 0.51.2 verified.\n'
    exit 0
fi

[[ $(hostname -s) == pop-os ]]
cat "$HOME/.agents/remote-work/POLICY.md" >/dev/null
export SC_RUNTIME
SC_RUNTIME="$(mktemp -d /tmp/solidcraft-v5-replay.XXXXXXXX)"
trap 'rm -rf -- "$SC_RUNTIME"' EXIT
mkdir -p "$SC_RUNTIME"/{tmp,cache,config,state,data,rebuilt}
export TMPDIR="$SC_RUNTIME/tmp" XDG_CONFIG_HOME="$SC_RUNTIME/config" XDG_CACHE_HOME="$SC_RUNTIME/cache"
export XDG_STATE_HOME="$SC_RUNTIME/state" XDG_DATA_HOME="$SC_RUNTIME/data"
export PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 RAYON_NUM_THREADS=1
export QT_QPA_PLATFORM=offscreen SOLIDCRAFT_GPU=cpu MALLOC_ARENA_MAX=2
unset DISPLAY WAYLAND_DISPLAY
ulimit -c 0
occt="$root/reports/v9-resume/deps/squashfs-root/usr"
analysis="$root/reports/v9-resume/gates/slicer-validation-20261105T214840Z/deps/analysis-venv/bin/python"

bounded() {
    local duration="$1"
    shift
    nice -n 5 timeout -k 5s "$duration" "$@"
}

cad() {
    local duration="$1"
    shift
    PYTHONHOME="$occt" PYTHONPATH="$occt/lib" bounded "$duration" "$occt/bin/python" "$@"
}

stack() {
    cad 230s "$own/frame_exact.py"
    bounded 180s python3 "$own/import_frame.py"
    bounded 60s python3 "$own/merge.py" "$SC_RUNTIME/rebuilt" "$SC_RUNTIME/frame-exact-native.sc"
    bounded 60s python3 "$own/staged.py" archive "$SC_RUNTIME/frame-exact-native.sc" "$SC_RUNTIME/rebuilt/Ø220-Combined-V5-STAGED-H.sc"
    python3 "$own/replay_checks.py" rebuild
}

native() {
    stack
    bounded 320s python3 "$own/native_proof.py" positive
    bounded 320s python3 "$own/native_proof.py" poses
    bounded 200s python3 "$own/native_proof.py" frame
    bounded 490s python3 "$own/native_proof.py" inventory
    bounded 280s python3 "$own/native_proof.py" standalone
    bounded 215s "$analysis" "$own/binding_proof.py"
    bounded 150s python3 "$v4/service_replay.py" E "$model"
    bounded 210s python3 "$own/interfaces.py" anchor
    bounded 160s python3 "$own/interfaces.py" escort
    python3 "$own/replay_checks.py" native
}

exports() {
    if [[ ! -d "$SC_RUNTIME/operating" ]]; then
        bounded 600s python3 "$own/native_proof.py" exports
    fi
}

operating() {
    if [[ ! -f "$SC_RUNTIME/frame-753-after.brep" ]]; then cad 230s "$own/frame_exact.py"; fi
    exports
    cad 200s "$own/continuous.py" fidelity
    cad 430s "$own/continuous.py" WS
    cad 195s "$own/continuous.py" thrust
    cad 195s "$own/continuous.py" pitch
    cad 190s "$own/continuous.py" fixed-wires
    cp -- "$SC_RUNTIME/operating/InstalledPiece181.step" "$SC_RUNTIME/operating/InstalledPiece326.step" "$SC_RUNTIME/"
    cad 285s "$ws/gear_sections.py" 0 15 29
    python3 "$own/replay_checks.py" operating
}

gear() {
    exports
    cp -- "$SC_RUNTIME/operating/InstalledPiece181.step" "$SC_RUNTIME/operating/InstalledPiece326.step" "$SC_RUNTIME/"
    cad 520s "$ws/gear_sections.py" $(seq 0 9) & first=$!
    cad 520s "$ws/gear_sections.py" $(seq 10 19) & second=$!
    cad 520s "$ws/gear_sections.py" $(seq 20 29) & third=$!
    local status=0
    for job in "$first" "$second" "$third"; do wait "$job" || status=1; done
    [[ $status == 0 ]]
    python3 "$own/replay_checks.py" gear
}

flex() {
    cad 230s "$own/frame_exact.py"
    exports
    bounded 90s "$v4/cad_env.sh" ../solidcraft-220-v5-wired-ws-integrated/flex_changed.py --delta
    for i in 0 5 10 15; do
        bounded 470s "$v4/cad_env.sh" ../solidcraft-220-v5-wired-ws-integrated/flex_changed.py $(seq "$i" "$((i+4))")
    done
    python3 "$own/replay_checks.py" flex
}

service() {
    if [[ ! -f "$SC_RUNTIME/frame-753-after.brep" ]]; then cad 230s "$own/frame_exact.py"; fi
    exports
    bounded 450s python3 "$own/staged.py" exports
    bounded 450s python3 "$own/staged.py" native
    for stage in B D E F G H A-right-late; do
        bounded 220s python3 "$v4/service_replay.py" "$stage" "$model"
    done
    bounded 480s python3 "$v4/service_replay.py" A "$model"
    bounded 360s "$v4/cad_env.sh" ../solidcraft-220-v5-wired-ws-integrated/flex_changed.py --delta
    for pose in installed exterior; do
        if [[ $pose == installed ]]; then
            scene="$model"
            name=installed
        else
            scene="$exterior"
            name=park-20/escort
        fi
        bounded 120s python3 "$v4/checks_final.py" wire-metrics "$scene" "$pose"
        bounded 130s "$v4/cad_env.sh" wire_readback.py "$SC_RUNTIME/final-wire-metrics-$pose.json" "$name"
    done
    bounded 140s python3 "$v4/native_checks.py" select "$model" shield2-stow
    mapfile -t stow_members < <(jq -r '.selected[]' "$SC_RUNTIME/select-shield2-stow.json")
    for i in "${!stow_members[@]}"; do
        bounded 145s python3 "$v4/native_checks.py" export "$model" shield2-stow "$i" "${stow_members[i]}"
    done
    bounded 140s python3 "$v4/stow_proof.py" "$model" "$exterior"
    for stage in D G H; do cad 440s "$own/service_exact.py" "$stage"; done
    python3 "$own/replay_checks.py" service
}

case "$mode" in
    --frame-stack)
        [[ $# == 2 ]]
        source="$(cd "$caller" && realpath -- "$1")"
        dest="$(cd "$caller" && realpath -m -- "$2")"
        [[ -f "$source" && -d "$(dirname -- "$dest")" && "$dest" == *.brep && ! -e "$dest" ]]
        cad 200s "$own/frame_exact.py" "$source" "$SC_RUNTIME/stacked.brep"
        cp --update=none -- "$SC_RUNTIME/stacked.brep" "$dest"
        ;;
    --replay)
        [[ $# -le 1 ]]
        case "${1:-all}" in
            rebuild) stack ;;
            native) native ;;
            operating) operating ;;
            service) service ;;
            gear) gear ;;
            flex) flex ;;
            animation) bounded 480s python3 "$own/animation.py" "$SC_RUNTIME/native-replay.gif" ;;
            all) native; operating; service ;;
            *) exit 2 ;;
        esac
        ;;
    *) printf 'Usage %s --verify | --replay [all|rebuild|native|operating|service|gear|flex|animation] | --frame-stack CURRENT_753.brep NEXT.brep\n' "$0" >&2; exit 2 ;;
esac
