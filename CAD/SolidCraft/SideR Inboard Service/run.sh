#!/usr/bin/env bash
set -euo pipefail
own="$(cd -- "$(dirname -- "$0")" && pwd -P)"
root="$(realpath "$own/../..")"
v4="$root/outputs/solidcraft-220-v4-combined-service"
ws="$root/outputs/solidcraft-220-v4-ws-clearance"
model="$own/Ø220-Combined-V5-SideR-REVIEW.sc"
checkpoint="$own/Ø220-Combined-V5-SideR-CHECKPOINT.sc"
export SIDE_V5_NATIVE_MODEL="$own/Ø220-Combined-V5-SideR-INBOARD.sc"
caller="$(pwd -P)"
export SOLIDCRAFT_CLI
SOLIDCRAFT_CLI="$(cat "$HOME/.local/opt/solidcraft-rcball/cli.path")"
printf '%s  %s\n' a2d30d0dcf23e10d7f0bf9f0cf56915ffc30317cfbbaf36ce46211747cf6603a "$SOLIDCRAFT_CLI" | sha256sum --strict --quiet -c -
[[ $("$SOLIDCRAFT_CLI" --version) == 'solidcraft-cli 0.51.2' ]]

(cd "$own" && sha256sum --strict --quiet -c SHA256SUMS)
(cd "$root" && sha256sum --strict --quiet -c "$own/inputs.sha256")
(cd "$v4" && sha256sum --strict --quiet -c "$own/v4-baseline.sha256" && sha256sum --strict --quiet -c SHA256SUMS)
(cd "$ws" && sha256sum --strict --quiet -c "$own/ws-seal.sha256" && ./run.sh --verify)
if ! baseline_log="$("$v4/run.sh" --verify 2>&1)"; then
    baseline_expected="$(cat "$own/receipts/v4-verify-expected.txt")"
    [[ $baseline_log == "$baseline_expected" ]] || { printf '%s\n' "$baseline_log" >&2; exit 1; }
    printf '%s\n' 'V4 verifies its own delivery and all inputs except the four pinned W/S files resealed by the independent W/S task.'
fi
cmp "$own/receipts/v4-side-e-witness.json" "$v4/receipts/side-e-witness.json"
cmp "$own/sider-stator-stop.step" "$v4/sider-stator-stop.step"
cmp "$own/sider-stator-section-x0.265.step" "$v4/sider-stator-section-x0.265.step"
if [[ ${1:---verify} == --verify ]]; then
    printf '%s\n' 'V5 package, exact V4 control archives, independent W/S seal and SolidCraft 0.51.2 verified.'
    exit 0
fi

[[ $(hostname -s) == pop-os ]]
cat "$HOME/.agents/remote-work/POLICY.md" >/dev/null
export SC_RUNTIME
SC_RUNTIME="$(mktemp -d /tmp/solidcraft-v5-side-replay.XXXXXXXX)"
trap 'rm -rf -- "$SC_RUNTIME"' EXIT
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 RAYON_NUM_THREADS=1 QT_QPA_PLATFORM=offscreen
export XDG_CACHE_HOME="$SC_RUNTIME/cache" XDG_CONFIG_HOME="$SC_RUNTIME/config"
mkdir -p "$XDG_CACHE_HOME" "$XDG_CONFIG_HOME"
unset DISPLAY WAYLAND_DISPLAY
ulimit -c 0

native() {
    timeout -k 5s 160s python3 "$own/$1" "${@:2}"
}
cad() {
    timeout -k 5s 240s "$own/cad.sh" "$@"
}

initial_exports() {
    native side_native.py export installed AxialRightBayFrame ConnectedTrialFrame InstalledPiece218 SideRStator SideRRotor SideRBottomKeeper SideRBottomKeeperM3_1 SideRBottomKeeperM3_2
    native side_native.py export installed InstalledPiece220 InstalledPiece224 InstalledPiece226 InstalledPiece067 FixturePlatform FixtureHandle FixtureMandrel InstalledPiece221
    native side_native.py export installed PitchRPart010 PitchRPart011 SteckOpenTray AxialBayBridge HandRPart031 InstalledPiece219 InstalledPiece215 InstalledPiece217 CNCShield1OpenTray
}
native_landed() {
    printf '%s\n' '{}' > "$SC_RUNTIME/empty-controls.json"
    native side_native.py candidate-pose "$model" landed "$SC_RUNTIME/empty-controls.json" AxialRightBayFrame SideRStator SideRRotor InstalledPiece220 ConnectedTrialFrame
    cp "$SC_RUNTIME/landed/AxialRightBayFrame.step" "$SC_RUNTIME/landed-right-frame.step"
    jq '{archive_sha256:.source,measurements:(.bodies|map_values(.metrics))}' "$SC_RUNTIME/landed/export-AxialRightBayFrame.json" > "$SC_RUNTIME/bypass-landed.json"
}
core() {
    native readback.py structure
    native side_native.py readback "$checkpoint"
    native readback.py service
    initial_exports
    native_landed
    cad web.py upper
    cad support.py
    cad qualify.py
    cad probes.py case
    cad probes.py bay
    cad probes.py outboard
    native inboard_native.py check
    cad inboard_qualify.py
    python3 "$own/check_receipts.py" "$SC_RUNTIME" core
}
station() {
    native select_peers.py "$1"
    local slots=3
    local -a pids=()
    for ((index=0;index<slots;index++)); do
        timeout -k 5s 520s python3 "$own/select_peers.py" "$1" "$index" "$slots" &
        pids+=("$!")
    done
    local status=0
    for pid in "${pids[@]}"; do wait "$pid" || status=1; done
    return "$status"
}
service() {
    station motor
    cad staging.py keeper
    cad stock_tools.py
    cad inboard.py
    for tag in F G H; do native downstream.py "$tag"; done
    native downstream_bounds.py
    python3 "$own/check_receipts.py" "$SC_RUNTIME" service
}
signed() {
    for drive in Main WS SideL SideR PitchL PitchR HandL HandR; do
        timeout -k 5s 150s python3 "$root/outputs/solidcraft-220-v3-mechanical-integrated/replay.py" "drive-$drive" "$SIDE_V5_NATIVE_MODEL"
    done
}
stack() {
    timeout -k 5s 240s "$v4/cad_env.sh" frame_geometry.py
    timeout -k 5s 240s "$ws/run.sh" --frame-relief "$SC_RUNTIME/replay-frame.brep" "$SC_RUNTIME/ws-stacked-left.brep"
}
case "$1" in
    --replay)
        case "${2:-core}" in
            core) core ;;
            service) core; service ;;
            stack) stack ;;
            drives) signed ;;
            full) core; service; signed; stack ;;
            *) exit 2 ;;
        esac
        ;;
    --apply-right-frame)
        [[ $# == 3 ]]
        in="$(cd "$caller" && realpath -- "$2")"
        out="$(cd "$caller" && realpath -m -- "$3")"
        [[ -f $in && $out == *.brep && ! -e $out && -d $(dirname -- "$out") ]]
        extension="${in##*.}"
        extension="${extension,,}"
        [[ $extension == brep || $extension == step || $extension == stp ]]
        cp -- "$in" "$SC_RUNTIME/request.$extension"
        cad portable.py "$SC_RUNTIME/request.$extension" "$SC_RUNTIME/result.brep"
        python3 - "$SC_RUNTIME/result.brep" "$out" <<'PYPORTABLE'
import shutil, sys
with open(sys.argv[1], "rb") as data, open(sys.argv[2], "xb") as result:
    shutil.copyfileobj(data, result)
PYPORTABLE
        ;;
    *) printf '%s\n' 'Usage: ./run.sh --verify | --replay [core|service|drives|stack|full] | --apply-right-frame IN.brep NEW.brep' >&2; exit 2 ;;
esac
