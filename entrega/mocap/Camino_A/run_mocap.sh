#!/usr/bin/env bash
set -euo pipefail
project_root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
python_exe="$project_root/.venv/bin/python"
if [[ ! -x "$python_exe" ]]; then
    echo 'Crear .venv e instalar requirements-mocap.txt; consultar GRABACION.md.' >&2
    exit 1
fi
cd -- "$project_root"
exec "$python_exe" mocap_producer.py "$@"
