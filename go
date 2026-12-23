#!/bin/bash
set -eu
cd "$(dirname "$0")"
export PATH=/usr/bin:/bin OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=2
exec .venv-local/bin/python -EsB supervisor.py "$@"
