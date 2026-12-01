#!/usr/bin/env bash
# filiV5 - ordenes rapidas mientras corre ./arrancar.sh (en OTRA terminal):
#   ./cobot.sh estado     posiciones y estado de los 4 motores
#   ./cobot.sh recover    desbloquear la NXP despues de un STOP o paro
#   ./cobot.sh stop       paro por software (frena y bloquea)
#   ./cobot.sh abrir      abrir el gripper
#   ./cobot.sh cerrar     cerrar el gripper hasta sentir la pieza
#   ./cobot.sh pinza      estado del gripper
WS="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source /opt/ros/jazzy/setup.bash
[ -f "$WS/install/setup.bash" ] && source "$WS/install/setup.bash"
exec python3 "$WS/herramientas/cobot.py" "$@"
