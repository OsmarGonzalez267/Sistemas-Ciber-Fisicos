#!/usr/bin/env python3
# Uso (con el launch APAGADO): python3 herramientas/prueba_uart.py [/dev/ttyACMx]

import glob
import sys
import serial
import time

PUERTO = sys.argv[1] if len(sys.argv) > 1 else (sorted(glob.glob("/dev/ttyACM*")) or ["/dev/ttyACM0"])[0]
BAUDIOS = 115200

print("================================")
print("    DIAGNOSTICO UART TLALOC")
print("================================")

try:
    with serial.Serial(
        port=PUERTO,
        baudrate=BAUDIOS,
        timeout=0.5,
        write_timeout=1,
        exclusive=True
    ) as ser:

        print("Puerto abierto:", ser.name)
        print("Esperando arranque de NXP...")

        # Tiempo por si la placa se reinicia
        time.sleep(3)

        # Mostrar cualquier mensaje inicial
        while ser.in_waiting:
            print("INICIAL:", repr(ser.readline()))

        print("\nEnviando PING...")

        for intento in range(5):

            ser.write(b"PING\n")
            ser.flush()

            print(f"\nPING enviado #{intento + 1}")

            inicio = time.monotonic()

            while time.monotonic() - inicio < 2:
                dato = ser.readline()

                if dato:
                    print("RX RAW:", repr(dato))
                    print(
                        "RX TEXTO:",
                        dato.decode(
                            "utf-8",
                            errors="replace"
                        ).strip()
                    )

            time.sleep(1)

        print("\nDiagnostico finalizado.")

except serial.SerialException as e:
    print("ERROR SERIAL:", e)

except PermissionError as e:
    print("ERROR DE PERMISOS:", e)

except KeyboardInterrupt:
    print("\nPrueba interrumpida.")
