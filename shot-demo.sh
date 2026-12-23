#!/bin/bash
set -eu
cd "$(dirname "$0")"
if ! test -x .venv-local/bin/python; then echo "Run bash setup.sh first." >&2; exit 1; fi
folder=$(.venv-local/bin/python -EsB fx_fixture.py)
case_id=$(./go new "$folder")
echo "$case_id" >&2
exec ./go shots "$case_id"
