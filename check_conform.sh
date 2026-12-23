#!/bin/bash
set -eu
POST_VIEW=desk HEADLESS=1 ./launch.sh "$1" > runs/check-url &
pid=$!
trap 'kill "$pid"' EXIT
sleep 1
: "${CHROME_BIN:?Set CHROME_BIN to a local Chromium executable and install playwright-core}"
node check_conform.cjs "$(head -1 runs/check-url)"
