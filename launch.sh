#!/bin/bash
set -eu
cd "$(dirname "$0")"
if [ "$#" = 0 ]; then
  if [ -z "${POST_VIEW:-}" ]; then exec ./go welcome; fi
  set -- "$(./go demo)"
fi
exec ./go "${POST_VIEW:-overview}" "$1"
