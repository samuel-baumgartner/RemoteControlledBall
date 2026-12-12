#!/usr/bin/env bash
set -euo pipefail
out="$(cd -- "$(dirname -- "$0")" && pwd -P)"
root="$(realpath "$out/../..")"
cd "$root"
[[ "$(hostname)" == pop-os ]]
remote-work policy >/dev/null
runtime="$(mktemp -d /tmp/sc220-delivery-replay.XXXXXXXX)"
trap 'rm -rf -- "$runtime"' EXIT
mkdir -p "$runtime"/{tmp,cache,config,state,data}
export PYTHONDONTWRITEBYTECODE=1 TMPDIR="$runtime/tmp"
export XDG_CACHE_HOME="$runtime/cache" XDG_CONFIG_HOME="$runtime/config"
export XDG_STATE_HOME="$runtime/state" XDG_DATA_HOME="$runtime/data"
export QT_QPA_PLATFORM=offscreen OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 RAYON_NUM_THREADS=2
unset DISPLAY WAYLAND_DISPLAY
cli="$(cat ~/.local/opt/solidcraft-rcball/cli.path)"
case "$1" in
    xt60)
        src="$root/outputs/solidcraft-220-xt60-service"
        home="$root/reports/v9-resume/deps/squashfs-root/usr"
        export XT60_SERVICE_TEMP="$runtime"
        PYTHONHOME="$home" PYTHONPATH="$home/lib" PYTHONUNBUFFERED=1 \
            bwrap --ro-bind / / --dev /dev --proc /proc --bind "$runtime" "$runtime" \
            --die-with-parent --chdir "$runtime" "$home/bin/python" "$src/export_source.py" \
            >"$out/xt60-export.log" 2>&1
        status=0
        python3 -u "$src/replay.py" "$cli" "$runtime" --verify || status=$?
        cp -- "$runtime/service-ledger.json" "$out/xt60-fresh-replay.json"
        cp -- "$runtime/solidcraft-stderr.log" "$out/xt60-replay-kernel.log"
        gzip -c "$runtime/mcp.log" > "$out/xt60-replay-rpc.log.gz"
        exit "$status"
        ;;
    mechanical|mechanical-extra)
        src="$root/outputs/solidcraft-220-mechanical-service"
        export SC_RUNTIME="$runtime"
        tar -xzf "$src/geometry-inputs.tar.gz" -C "$runtime"
        if [[ "$1" == mechanical ]]; then
            for scope in bay_seam interfaces rear_keeper shoulder_drops; do
                args=()
                [[ "$scope" != interfaces ]] || args=(--cap-lift)
                python3 -u "$src/$scope.py" "${args[@]}"
            done
            python3 -u "$src/proof.py" bay
        else
            python3 -u "$src/interfaces.py" --packet-only
            python3 -u "$out/replay_bounded_mechanical.py" cap
            python3 -u "$out/replay_bounded_mechanical.py" shoulder
        fi
        for file in "$runtime"/proof-*.json; do
            cp -- "$file" "$out/replay-${file##*/}"
        done
        tar -czf "$out/$1-replay-rpc.tar.gz" -C "$runtime" $(cd "$runtime" && compgen -G 'proof-*.jsonl') $(cd "$runtime" && compgen -G 'proof-*.stderr.log')
        ;;
    *) exit 2 ;;
esac
