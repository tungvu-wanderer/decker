#!/usr/bin/env bash
# Build the decker firmware. Runs inside zmkfirmware/zmk-build-arm:stable, both in CI and locally.
#
#   zmk/build.sh OUT_DIR
#
# ZMK's reusable workflow can't take a nested config path (west would make zmk/ the workspace,
# where it also clones ZMK itself), so zmk/config is copied into a separate workspace at
# $ZMK_WS (default /tmp/zmk-ws), which is reused between runs.
set -euo pipefail

here=$(cd "$(dirname "$0")" && pwd)
out=$(mkdir -p "$1" && cd "$1" && pwd)
ws=${ZMK_WS:-/tmp/zmk-ws}

mkdir -p "$ws"
rm -rf "$ws/config"
cp -R "$here/config" "$ws/config"
cd "$ws"
[ -d .west ] || west init -l config
west update --fetch-opt=--filter=tree:0
west zephyr-export

west build -p -s zmk/app -d build/decker -b nice_nano_v2 -S studio-rpc-usb-uart -- \
    -DZMK_CONFIG="$ws/config" -DSHIELD=decker -DCONFIG_ZMK_STUDIO=y
cp build/decker/zephyr/zmk.uf2 "$out/decker-nice_nano_v2-zmk.uf2"
