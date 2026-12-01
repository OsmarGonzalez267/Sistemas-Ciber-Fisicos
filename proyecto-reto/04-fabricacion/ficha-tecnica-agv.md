# Ficha técnica del AGV

Plataforma móvil del MoMa: chasis omnidireccional con 4 ruedas mecanum sobre el que va montado el brazo.

## Dimensiones (CAD)

| | Valor |
|---|---|
| Largo | 684 mm de rueda a rueda (chasis: 600 mm) |
| Ancho | 465 mm por fuera de las ruedas (chasis: 400 mm) |
| Altura | 191 mm hasta la base superior; unos 910 mm con el brazo en la pose del CAD |
| Despeje al piso | unos 33 mm |
| Distancia entre ejes (cinemática) | 515 mm |
| Vía entre centros de rueda (cinemática) | 399 mm |

## Peso

- El CAD da **22.3 kg**, pero no es el peso real: unas 30 piezas no tienen material asignado y la batería, la NUC
  y los RoboClaw no están modelados.
- La estimación de ingeniería da unos **29 kg** sin pieza. El diseño usa **35 kg**.
- Falta pesarlo en báscula.

## Capacidad de carga

- Diseñado para **35 kg** en total, con una pieza de **2–5 kg** en el gripper.
- Carga de diseño por rueda: **482 N**.
- Con 5 kg en el extremo del brazo, el factor de seguridad contra vuelco es de solo **1.7**.
- No hay pruebas de carga. Solo se probaron los motores en banco y las 4 ruedas girando en el chasis sin apoyar.

## Materiales

| Parte | Material |
|---|---|
| Chasis | tubular de acero cal. 18, soldado |
| Bases | MDF |
| Ruedas | cubiertas de PETG, rodillos de TPU 95A, ejes de acero de 1/4 in con rodamientos R4-ZZ |
| Brazo | eslabones de aluminio 6061-T6 |

## Motores

- 4 motorreductores **CHP 42GP-775**: 24 V, relación 1:49, 165 rpm a la salida, con encoder de cuadratura.
- Velocidad teórica sin carga: **1.46 m/s**.

## Drivers y encoders

- 2 **Basicmicro RoboClaw 2x45A**, controlados por Packet Serial desde la FRDM-A-S32K344, con un PI por rueda a 100 Hz.
- Los encoders son de cuadratura. Falta medir su resolución; el firmware usa 4096 como valor provisional.

## Batería y alimentación

- **LiFePO4 de 24 V y 20 Ah** (480 Wh) con BMS.
- Los 24 V pasan por el paro de emergencia a los RoboClaw, y un convertidor DC-DC da 5 V para la lógica.
- Falta definir cómo se alimentan la NUC y el brazo.

## Software y fabricación

- **Software:** SolidWorks 2026, con Simulation para la FEA y SolidWorks CAM para las piezas del brazo; Bambu Studio
  para imprimir.
- **Procesos:** soldadura del chasis, impresión 3D FDM de las ruedas, maquinado CNC de los eslabones del brazo en la
  Haas VF-3 y corte de placas por DXF.

## Cálculos y simulaciones

- Memoria de cargas de la rueda.
- Par necesario.
- Capacidad estimada de cada elemento ([`simulacion/rueda-mecanum-capacidad-estimada.md`](simulacion/rueda-mecanum-capacidad-estimada.md)).
- FEA de la rueda en tres estudios (peso, torsión y combinado): factor de seguridad de 3.9 en el hub; el punto débil
  es la unión entre capas del PETG ([`simulacion/rueda-mecanum-simulacion-fea.md`](simulacion/rueda-mecanum-simulacion-fea.md)).
- Cálculo de vuelco.
- Identificación de los motores y sintonía del PI.

## Justificación de diseño

- El cambio de perfil de aluminio a tubular de acero no quedó registrado; la razón probable es el costo. Falta
  confirmarlo con el equipo.
