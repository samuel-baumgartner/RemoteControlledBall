#!/usr/bin/env bash
set -euo pipefail
out="$(cd -- "$(dirname -- "$0")" && pwd -P)"
cd "$out/../.."
cli="$(cat ~/.local/opt/solidcraft-rcball/cli.path)"
[[ "$("$cli" --version)" == 'solidcraft-cli 0.51.2' ]]
[[ "$(sha256sum "$cli" | cut -d ' ' -f 1)" == "$(cat outputs/solidcraft-220-xt60-service/solidcraft-cli.sha256)" ]]
sha256sum "$cli"
sha256sum --strict -c outputs/solidcraft-220-mechanical-service/source-pins.sha256
sha256sum --strict -c outputs/solidcraft-220-xt60-service/inputs.sha256
for directory in solidcraft-220-mechanical-service solidcraft-220-xt60-service; do
    (cd "outputs/$directory" && sha256sum --strict -c SHA256SUMS)
done
for release in shoulder-service axial-bay-release bench-assembly; do
    source="outputs/motor-62-220mm-$release"
    (cd "$source" && sha256sum --strict -c SHA256SUMS)
    sha256sum --strict -c "$source/inputs.sha256"
done
