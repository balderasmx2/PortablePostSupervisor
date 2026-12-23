#!/bin/bash
set -eu
cd "$(dirname "$0")"
for bin in ffmpeg ffprobe pdftotext; do command -v "$bin"; done
/usr/bin/python3 -m venv --copies .venv-local
.venv-local/bin/python -I -m pip install --only-binary=:all: -r requirements.txt
