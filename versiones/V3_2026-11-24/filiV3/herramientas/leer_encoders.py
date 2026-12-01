#!/usr/bin/env python3
# Uso (con el launch APAGADO, el puente es el unico dueno del puerto):
#   python3 herramientas/leer_encoders.py [/dev/ttyACMx]

import glob
import sys
import time
import serial

PUERTO = sys.argv[1] if len(sys.argv) > 1 else (sorted(glob.glob("/dev/ttyACM*")) or ["/dev/ttyACM0"])[0]
BAUDIOS = 115200

def main():
    print("=== MoMa: lectura de encoders ===")
    print("Solo envia PING y STATUS")
    print("No envia comandos de movimiento")

    with serial.Serial(
        PUERTO,
        BAUDIOS,
        timeout=0.2,
        write_timeout=0.5,
        exclusive=True
    ) as ser:

        time.sleep(1.0)
        ser.reset_input_buffer()

        ser.write(b"PING\n")
        ser.flush()

        ultimo_status = 0.0

        try:
            while True:
                ahora = time.monotonic()

                if ahora - ultimo_status >= 1.5:
                    ser.write(b"STATUS\n")
                    ser.flush()
                    ultimo_status = ahora

                linea = ser.readline()

                if linea:
                    texto = linea.decode(
                        "utf-8", errors="replace"
                    ).strip()

                    if texto.startswith(("STAT ", "SYNC ", "PONG",
                                         "ERR", "ALERTA")):
                        print(texto, flush=True)

        except KeyboardInterrupt:
            print("\nLectura detenida.")

if __name__ == "__main__":
    main()

