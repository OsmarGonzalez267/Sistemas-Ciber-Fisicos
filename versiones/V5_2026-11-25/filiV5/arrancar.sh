#!/usr/bin/env bash
# filiV5 - arranca el MoMa en UNA terminal: MoveIt 2 + RViz + puente Tlaloc V5 (brazo + gripper).
#
#   ./arrancar.sh                 SIM: la NXP simula, el brazo NO se mueve
#   ./arrancar.sh real            REAL: trayectorias seguidas (queda listo al terminar cada una)
#   ./arrancar.sh real latch      REAL: STOP al terminar cada trayectoria -> ./cobot.sh recover
#   ./arrancar.sh build           solo recompilar (despues de cambiar algo en src/)
#   ./arrancar.sh ... completo    ver la salida COMPLETA de ROS (sin filtro)
#   Extras para el launch:        vel:=12  err_max:=1.0  colision:=false  port:=/dev/ttyACM1
#
# En cualquier modo, una falla, cancelacion o paro deja la NXP bloqueada: ./cobot.sh recover.
# La salida completa siempre queda en logs/ (se guardan los ultimos 15).
# Firmware requerido en la NXP: Tlaloc V3.1 (proyecto S32DS Tlaloc_Cobot).

WS="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
MODO="sim"; LATCH="false"; SOLO_BUILD=0; COMPLETO=0; EXTRA=()
for a in "$@"; do
    case "$a" in
        sim|real) MODO="$a" ;;
        latch)    LATCH="true" ;;
        nolatch)  LATCH="false" ;;   # (ya es el defecto; se acepta por costumbre)
        build)    SOLO_BUILD=1 ;;
        completo) COMPLETO=1 ;;
        *:=*)     EXTRA+=("$a") ;;
        *) echo "Argumento desconocido: $a  (mira la cabecera de arrancar.sh)"; exit 1 ;;
    esac
done

if [ -t 1 ]; then V=$'\e[32m'; R=$'\e[31m'; A=$'\e[33m'; G=$'\e[90m'; N=$'\e[1m'; X=$'\e[0m'
else V=; R=; A=; G=; N=; X=; fi
ok()    { echo "  ${V}✔${X} $*"; }
falla() { echo "  ${R}✖ $*${X}"; exit 1; }
aviso() { echo "  ${A}⚠ $*${X}"; }

echo
echo "${N}  MoMa · filiV5 · modo ${MODO^^}${X}  ${G}(brazo TRJ + gripper, Tlaloc V3.1)${X}"
echo "  ${G}──────────────────────────────────────────────${X}"

source /opt/ros/jazzy/setup.bash 2>/dev/null || falla "No encuentro ROS 2 Jazzy (/opt/ros/jazzy)"
python3 -c "import serial" 2>/dev/null || falla "Falta pyserial: sudo apt install python3-serial"
mkdir -p "$WS/logs"

# 1) Mallas STL: si faltan, se copian de filiV4, filiV3 o filiVS (no van en el .tgz por peso).
RECOMPILAR=0
for paq in amr_description compa_fili_pc; do
    if ! ls "$WS/src/$paq/meshes/"*.[sS][tT][lL] >/dev/null 2>&1; then
        ORIGEN=""
        for previo in filiV4 filiV3 filiVS; do
            d="$HOME/moma_final_ws/$previo/src/$paq/meshes"
            ls "$d/"*.[sS][tT][lL] >/dev/null 2>&1 && { ORIGEN="$d"; break; }
        done
        [ -n "$ORIGEN" ] || falla "Faltan las mallas STL de $paq (src/$paq/meshes)"
        mkdir -p "$WS/src/$paq/meshes" && cp "$ORIGEN/"*.[sS][tT][lL] "$WS/src/$paq/meshes/"
        RECOMPILAR=1
    fi
done
ok "Mallas STL"

# 2) Compilar si hace falta (salida a logs/build.log).
if [ "$SOLO_BUILD" = 1 ] || [ "$RECOMPILAR" = 1 ] || [ ! -f "$WS/install/setup.bash" ]; then
    printf "  … Compilando (colcon build)"
    INICIO=$SECONDS
    if (cd "$WS" && colcon build --symlink-install > "$WS/logs/build.log" 2>&1); then
        printf "\r"; ok "Compilado en $((SECONDS-INICIO)) s            "
    else
        printf "\r"; tail -20 "$WS/logs/build.log"; falla "colcon build fallo (log: logs/build.log)"
    fi
    [ "$SOLO_BUILD" = 1 ] && { echo; echo "  Listo. Ahora: ./arrancar.sh"; exit 0; }
fi
source "$WS/install/setup.bash"

# 3) moma_moveit_config debe salir de ESTE workspace (no de Fili ni filiVS).
PREF="$(ros2 pkg prefix moma_moveit_config 2>/dev/null)"
case "$PREF" in
    "$WS"/*) ok "Workspace filiV5" ;;
    *) falla "moma_moveit_config viene de '$PREF'. Quita el 'source' de otros workspaces de ~/.bashrc o abre una terminal nueva." ;;
esac

# 4) Puerto de la NXP.
PUERTO_EXTRA="$(printf '%s\n' "${EXTRA[@]}" | sed -n 's/^port:=//p')"
if [ -n "$PUERTO_EXTRA" ]; then
    [ -e "$PUERTO_EXTRA" ] || falla "No existe $PUERTO_EXTRA"
    ok "NXP en $PUERTO_EXTRA"
else
    PUERTOS=(/dev/ttyACM*)
    [ -e "${PUERTOS[0]}" ] || falla "No hay /dev/ttyACM*: conecta la NXP por USB"
    [ "${#PUERTOS[@]}" -eq 1 ] || falla "Hay varios puertos (${PUERTOS[*]}): agrega port:=/dev/ttyACMx"
    ok "NXP en ${PUERTOS[0]}"
fi
if command -v fuser >/dev/null && fuser "${PUERTO_EXTRA:-${PUERTOS[0]}}" >/dev/null 2>&1; then
    falla "Otro programa tiene abierto el puerto de la NXP (cierralo: fuser -v ${PUERTO_EXTRA:-${PUERTOS[0]}})"
fi

# 5) Confirmacion del modo REAL.
if [ "$MODO" = "real" ]; then
    echo
    echo "  ${A}${N}MODO REAL: el brazo se va a mover.${X}"
    echo "   - La NXP se reinicio con el brazo en GUARDADO (sobre los topes)"
    echo "   - Nadie dentro del alcance del brazo"
    echo "   - Paro fisico a la mano"
    echo "   - Obstaculos agregados en RViz (Scene Objects) con 3-5 cm de margen"
    echo "   - La NXP tiene grabado Tlaloc V3.1 (brazo + gripper)"
    if [ "$LATCH" = "true" ]; then
        echo "   - Al terminar cada trayectoria: ./cobot.sh recover (en otra terminal)"
    else
        echo "   - Trayectorias seguidas; si algo falla o usas el paro: ./cobot.sh recover"
    fi
    read -r -p "  Escribe SI para continuar: " RESP
    [ "$RESP" = "SI" ] || { echo "  Cancelado."; exit 1; }
fi

# 6) Lanzar. Log completo en logs/; en pantalla solo lo importante.
LOG="$WS/logs/$(date +%Y-%m-%d_%H%M%S)_${MODO}.log"
ls -1t "$WS"/logs/*_sim.log "$WS"/logs/*_real.log 2>/dev/null | tail -n +16 | xargs -r rm -f
echo
echo "  ${G}Log completo: ${LOG#$WS/}${X}"
echo "  ${G}En otra terminal: ./cobot.sh estado | recover | stop | abrir | cerrar    Demo: ./demo.sh    Salir: Ctrl+C${X}"
echo "  ${G}──────────────────────────────────────────────${X}"

trap ':' INT   # Ctrl+C lo recibe ros2 launch (cierra todo en orden); el script sigue
if [ "$COMPLETO" = 1 ]; then
    ros2 launch "$WS/moma_V5.launch.py" modo:="$MODO" latch_final:="$LATCH" "${EXTRA[@]}" 2>&1 | tee -i "$LOG"
else
    ros2 launch "$WS/moma_V5.launch.py" modo:="$MODO" latch_final:="$LATCH" "${EXTRA[@]}" 2>&1 \
        | tee -i "$LOG" | python3 -u "$WS/herramientas/consola.py"
fi
echo
echo "  ${G}MoMa cerrado. Log completo: ${LOG#$WS/}${X}"
