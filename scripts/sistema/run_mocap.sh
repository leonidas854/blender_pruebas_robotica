#!/usr/bin/env bash
set -euo pipefail
project_root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)"
python_exe="$project_root/.venv/bin/python"
if [[ ! -x "$python_exe" ]]; then
    python_exe="$(command -v python3)"
fi
cd -- "$project_root"
export PYTHONPATH="$project_root/src:${PYTHONPATH:-}"
exec "$python_exe" src/camino_1/mocap_producer.py "$@"
