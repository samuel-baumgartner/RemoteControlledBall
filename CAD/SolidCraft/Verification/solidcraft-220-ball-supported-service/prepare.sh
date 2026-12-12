#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
own="$PWD"
base="$(realpath ../solidcraft-220-ball-service-closure)"
stock="$(realpath ../solidcraft-220-ball-removable-supports)"
integrated="$(realpath ../solidcraft-220-ball-integrated)"
source "$base/setup.sh"
cp "$base/receipts/source-stage-entry-inventory.json" "$SC_RUNTIME/inventory.json"
native "$base/native_geometry.py" transfer "$integrated/internal/Ø220-Ball.sc"
native "$stock/transfer.py" padded "$own/internal/Ø220-Ball.sc"
