#!/usr/bin/env bash
# Corre el firmware Tlaloc (main.c + gripper.c REALES) en la PC con drivers simulados.
#   bash correr.sh                      usa ../Tlaloc_Cobot/src
#   bash correr.sh CARPETA_SRC [-q]     otra carpeta con main.c, gripper.c, gripper.h
# Requiere un compilador C para PC. En Windows:  py -m pip install ziglang
S="$(cd "$(dirname "$0")" && pwd)"
SRC="${1:-$S/../Tlaloc_Cobot/src}"; shift 2>/dev/null
B="$S/build"; rm -rf "$B"; mkdir -p "$B"
for h in Mcal Clock_Ip Siul2_Port_Ip Siul2_Port_Ip_Cfg Siul2_Dio_Ip FlexCAN_Ip OsIf Lpuart_Uart_Ip \
         IntCtrl_Ip Emios_Mcl_Ip Emios_Mcl_Ip_Sa_PBcfg Emios_Pwm_Ip Emios_Pwm_Ip_Sa_PBcfg Adc_Sar_Ip \
         Adc_Sar_Ip_PBcfg; do echo '#include "sim_rtd.h"' > "$B/$h.h"; done
cp "$S/stubs/sim_rtd.h" "$SRC/gripper.h" "$SRC/gripper.c" "$B/"
# Registros DWT -> variables del simulador; main() -> tlaloc_main() (el guion tiene su main)
sed -e 's/(\*(volatile uint32_t \*)0xE000EDFCUL)/(sim_demcr)/' \
    -e 's/(\*(volatile uint32_t \*)0xE0001000UL)/(sim_dwt_ctrl)/' \
    -e 's/(\*(volatile uint32_t \*)0xE0001004UL)/(*sim_cyccnt())/' \
    -e 's/(\*(volatile uint32_t \*)0xE0001FB0UL)/(sim_lar)/' \
    -e 's/^int main(void) {/int tlaloc_main(void) {/' "$SRC/main.c" > "$B/main.c"
grep -q "0xE000" "$B/main.c" && { echo "quedaron registros DWT sin simular"; exit 1; }
if command -v gcc >/dev/null; then CC=(gcc); else CC=(py -m ziglang cc); fi
"${CC[@]}" -std=c99 -O1 -g -Wall -Wextra -Wno-unused-parameter -fno-sanitize=undefined \
   -I"$B" -o "$B/sim.exe" "$B/main.c" "$B/gripper.c" "$S/sim.c" -lm || exit 1
"$B/sim.exe" "$@"
