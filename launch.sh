#!/bin/bash
set -eu
cd "$(dirname "$0")"
if [ "$#" = 0 ]; then set -- "$(./go demo)"; fi
exec ./go "${POST_VIEW:-overview}" "$1"
