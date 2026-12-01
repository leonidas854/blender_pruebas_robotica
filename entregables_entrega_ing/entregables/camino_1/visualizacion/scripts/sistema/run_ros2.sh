#!/usr/bin/env bash
# Usa ROS2 local o el contenedor ros2dev ya instalado; no instala dependencias.
set -euo pipefail
if [[ -f /opt/ros/humble/setup.bash ]]; then
    set +u
    source /opt/ros/humble/setup.bash
    set -u
    export ROS_DOMAIN_ID="${ROS_DOMAIN_ID:-42}"
    export ROS_LOCALHOST_ONLY=1
    exec "$@"
fi
if command -v distrobox >/dev/null && podman container exists ros2dev; then
    SCRIPT_PATH="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)/run_ros2.sh"
    exec distrobox enter ros2dev -- bash "$SCRIPT_PATH" "$@"
fi
echo 'No se encontró ROS2 Humble local ni el contenedor ros2dev.' >&2
exit 1
