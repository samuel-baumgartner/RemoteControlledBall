# Set up one private, headless CAD work directory for verify and replay.
export SC_RUNTIME
export SOLIDCRAFT_CLI="$(cat "$HOME/.local/opt/solidcraft-rcball/cli.path")"
export PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 RAYON_NUM_THREADS=1
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MALLOC_ARENA_MAX=2
export QT_QPA_PLATFORM=offscreen SOLIDCRAFT_GPU=cpu
unset DISPLAY WAYLAND_DISPLAY
ulimit -c 0
mkdir -p "$SC_RUNTIME"/{tmp,cache,config,data,state}
export TMPDIR="$SC_RUNTIME/tmp" XDG_CONFIG_HOME="$SC_RUNTIME/config" XDG_CACHE_HOME="$SC_RUNTIME/cache"
export XDG_DATA_HOME="$SC_RUNTIME/data" XDG_STATE_HOME="$SC_RUNTIME/state"
cad_root="$(realpath ../..)/reports/v9-resume/deps/squashfs-root/usr"
native() { timeout -k 5s 680s python3 -B "$@"; }
occt() (
    export PYTHONHOME="$cad_root" PYTHONPATH="$cad_root/lib"
    timeout -k 5s 600s bwrap --ro-bind / / --proc /proc --dev /dev --bind "$SC_RUNTIME" "$SC_RUNTIME" \
        --chdir "$SC_RUNTIME" --die-with-parent "$cad_root/bin/python" -B "$@"
)
