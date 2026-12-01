# MoMa — robot completo (brazo + gripper + ruedas + Nav2 + LiDAR + IMU + cámara)

Versión integrada (2026-11-27). Une el trabajo del equipo del brazo (filiV5: puente V5, gripper, MoveIt,
`moma_horizontal`, demo) con el de la plataforma (chasis, puente de ruedas, Nav2, LiDAR, IMU, cámara).
Un solo comando arranca todo el robot.

## Cómo funciona

```
RViz ─┬─ MoveIt ── puente del brazo (nodes/arm_bridge.py) ── UART ── NXP brazo (Tlaloc V3.1) ── CAN ── motores
      │                                                                                     ├─ PWM ── servo del gripper
      │                                                                                     └─ ADC ── sensor de fuerza
      └─ Nav2 ──── /cmd_vel ── puente de ruedas (moma_wheels) ── UART ── Tlaloc ruedas (Motores_AMR_IMU) ── 4 ruedas mecanum
                                       └─ /odom, /joint_states (ruedas), /imu  →  EKF: TF odom -> base_footprint
LiDAR RPLIDAR A1 ── /scan ── filtro (sin el propio robot) ── /scan_filtered ── obstáculos de Nav2 y mapeo (slam_toolbox)
Cámara C270 ─────── /camara/image_raw, /camara/camera_info (calibrada, frame camera_optical_frame)
```

| Placa | Firmware | Velocidad del puerto |
|---|---|---|
| Tlaloc del brazo (NXP) | Tlaloc V3.1 (proyecto S32DS Tlaloc_Cobot) | 115200 |
| Tlaloc de ruedas | Motores_AMR_IMU | 230400 |

## Antes de cada sesión

1. Brazo en GUARDADO, apoyado en sus topes. Gripper sin nada entre los dedos.
2. Reiniciar la NXP del brazo (botón reset o desconectar/conectar el USB).
   La NXP no tiene posición absoluta: al arrancar toma la posición del brazo como GUARDADO.
   Si se reinicia con el brazo en otro lado, todas las posiciones quedan mal.
   Al arrancar también abre el gripper y pone el sensor en cero (tara).
3. Encender la placa de ruedas con el robot QUIETO: la IMU se calibra los primeros 5 s.
4. Conectar el LiDAR y la cámara.

## Uso

Primera vez (o después de cambiar algo en `src/`):
```bash
./start.sh build
```

Terminal 1 — todo el robot:
```bash
./start.sh arm_port:=/dev/serial/by-id/... wheel_port:=/dev/serial/by-id/... camera_device:=/dev/videoN
```
- Si falta un puerto o no existe, `start.sh` enlista los puertos y cámaras conectados.
- Usar las rutas `/dev/serial/by-id/...` de las dos Tlaloc: los números `/dev/ttyACMx` cambian.
- Pide escribir `SI` antes de arrancar. Ctrl+C cierra todo.

Opciones:

| Opción | Qué hace |
|---|---|
| `lidar_port:=/dev/...` | puerto del LiDAR; por defecto su ruta fija `/dev/serial/by-id/usb-Silicon_Labs_CP2102_USB_to_UART_Bridge_Controller_0001-if00-port0` (no cambia si el USB se reconecta) |
| `latch` | STOP al terminar cada trayectoria del brazo (`./cobot.sh recover` después de cada una) |
| `vel:=12` | velocidad máxima del brazo en grados/s (defecto 18, tope 20) |
| `err_max:=1.0` | error de seguimiento máximo predicho del brazo (defecto 1.2) |
| `collision:=false` | no revisar la curva real del brazo contra la escena |
| `full` | ver la salida completa de ROS (sin filtro) |
| `map` | además mapeo con slam_toolbox (ver "Mapeo"; guardar con `./save_map.sh nombre`) |

La salida completa de cada sesión queda en `logs/` (últimas 15).

Terminal 2 — órdenes rápidas del brazo y gripper:
```
./cobot.sh estado      posición, velocidad y corriente de los 4 motores
./cobot.sh recover     desbloquear la NXP después de un STOP, falla o paro
./cobot.sh stop        paro por software (frena y bloquea)
./cobot.sh abrir       abrir el gripper
./cobot.sh cerrar      cerrar el gripper hasta sentir la pieza
./cobot.sh pinza       estado del gripper (ángulo, fuerza, umbral)
```

Terminal 2 — demo con posiciones guardadas (`demo_poses.yaml`, se edita a mano):
```
./demo.sh                     rutina "demo" una vez
./demo.sh demo 3              la rutina "demo" 3 veces
./demo.sh pinza               abrir, cerrar y abrir el gripper
./demo.sh ir vertical         ir a una sola posición
./demo.sh grabar mesa_1       guardar la posición ACTUAL del brazo como "mesa_1"
./demo.sh lista               ver posiciones y rutinas
```
En una rutina, `abrir` y `cerrar` son pasos del gripper. Ctrl+C detiene el brazo.

Gripper horizontal a un punto (x, y, z en metros desde el centro del chasis; X al frente, Y a la izquierda, Z arriba):
```bash
python3 tools/moma_ir.py X Y Z          # calcula y EJECUTA
python3 tools/moma_ir.py X Y Z --ver    # solo vista previa
```
O por tópico: `/moma/objetivo` (`geometry_msgs/Point`) ejecuta, `/moma/ver` solo muestra.

## RViz (una sola ventana)

Marco fijo: `odom`.

- **Brazo:** panel MotionPlanning. Velocity y Accel. Scaling en 1.00. Goal State `guardado` o `home_vertical`.
  Obstáculos en la pestaña Scene Objects, con 3–5 cm de margen.
- **Gripper horizontal:** arrastrar la esfera "Objetivo gripper horizontal". VERDE = alcanzable
  (fantasma en "Vista previa gripper horizontal"), ROJA = no alcanzable. Clic derecho sobre la esfera → Ejecutar.
- **Navegación:** botón **2D Goal Pose** y clic + arrastrar en el piso (posición y orientación de la meta).
  Se ven los mapas de costos, la ruta y los puntos del LiDAR.
- **Cámara:** display "Camara".

## Navegación (Nav2)

- Sin mapa: todo en el marco `odom` (odometría de las ruedas). Las metas son relativas a donde arrancó el robot.
- Controlador MPPI en modo omnidireccional (el robot se mueve de lado). Planeador NavFn.
- Velocidades: 0.15 m/s en x y en y, 0.5 rad/s de giro (la mitad de lo diseñado, para las primeras pruebas).
- Contorno del robot: 0.684 × 0.465 m (chasis con ruedas, sin el brazo estirado).
- Tolerancia de la meta: 5 cm y ~3°.
- Obstáculos: LiDAR filtrado (`/scan_filtered`, sin los puntos del propio robot), con 0.55 m de inflado.
- El puente de ruedas manda velocidad 20 veces por segundo; si Nav2 deja de mandar, manda cero.
  La placa frena sola si pasan 250 ms sin órdenes.
- Configuración: `src/moma_bringup/config/nav2_params.yaml`.

## Mapeo (slam_toolbox)

```
./start.sh arm_port:=... wheel_port:=... camera_device:=... map     # arranca todo + slam_toolbox
./save_map.sh nombre                                                # en otra terminal, ANTES de cerrar
```

- El mapa se arma mientras mueves el robot (teclado o Nav2) y se ve en RViz ("Mapa (slam_toolbox)").
- Moverlo despacio y pasar por todo el lugar; regresar a lugares ya vistos ayuda a cerrar el mapa.
- `save_map.sh` lo guarda en `maps/nombre.yaml` + `maps/nombre.pgm` (pregunta antes de reemplazar uno que ya exista).
- Marcos: `map → odom` (slam_toolbox) `→ base_footprint` (EKF). Nav2 sigue en `odom`: navegar con el mapa guardado
  (localizarse en él) todavía no está hecho.
- Usa `/scan_filtered`. Filtro: `src/moma_bringup/config/laser_filter.yaml` (caja = contorno del robot, quita los
  perfiles del chasis, el cable del centro y la rueda trasera izquierda). Configuración: `config/slam_toolbox.yaml`.

## IMU

En la Tlaloc de ruedas (MPU-6500), en el centro del chasis, 2.5 cm arriba del eje de las ruedas (`imu_link`).
Publica `/imu` (`sensor_msgs/Imu`): velocidad angular (sin desfase) y aceleración (con gravedad); sin orientación.
No publica mientras se calibra (primeros 5 s) ni si marca error. Si arranca sin calibración, publica y avisa.

## Cámara

Logitech C270 en el gripper. 640×480, 30 fps, brillo 128. Calibración en `src/moma_camera/config/c270.yaml`
(error de reproyección ~0.35 px). Si se cambia la resolución hay que recalibrar.
Tópicos: `/camara/image_raw`, `/camara/camera_info`. Frame: `camera_optical_frame` (en el URDF, sobre `Link_4`).

## Calibrar el gripper (con `./start.sh` APAGADO)

```bash
python3 tools/terminal_nxp.py /dev/serial/by-id/...   # puerto del brazo
```
```
GRIP_FUERZA        lectura del sensor (RAW cruda, F sobre la tara, U umbral)
GRIP_TARA          sensor en cero (gripper abierto, sin tocar nada)
GRIP_UMBRAL=1500   fuerza para considerar "agarrado" (defecto: mitad del rango)
GRIP_HIST=375      histéresis H (< U); si F baja de U-H re-aprieta (defecto U/4)
GRIP_ANG=40        mover a un ángulo (0..81) para revisar la mecánica
GRIP_CERRAR / GRIP_ABRIR / GRIP_ESTADO / STATUS / VERSION / PING
```
La tara y el umbral se pierden al reiniciar la NXP.

Cómo decide (histéresis):
```
F >= U      3 lecturas seguidas -> AGARRADO (deja de cerrar)
U-H..U      no hace nada
F < U-H     3 lecturas seguidas -> re-aprieta despacio hasta U (máx. 100 us más que el contacto)
F < U/3     3 lecturas seguidas -> PIEZA_PERDIDA (se queda quieto)
```
Abierto = 556 us y cerrado = 1400 us, fijos en el firmware (src/gripper.c).

## Seguridad

- **Si se cierra el puente del brazo o el de ruedas, se apaga todo.**
- Paro enclavado del brazo: cualquier falla, cancelación, `./cobot.sh stop`, Ctrl+C de la demo o el paro físico
  frena los 4 motores y deja la NXP BLOQUEADA hasta `./cobot.sh recover`.
  - Paro FÍSICO: el gripper se queda donde está (no suelta la pieza) y no acepta órdenes hasta soltar el botón y hacer recover.
  - STOP por software o falla del brazo: el gripper SÍ sigue funcionando.
- Ruedas: si se pierde la conexión con la placa, ésta frena sola (watchdog de 250 ms).

## Límites

| | |
|---|---|
| Brazo, posición (grados) | J0 −200..200, J1 −107.41..105.65, J2 −157.24..152.10, J3 −126.565..125 |
| Brazo, MoveIt | 18 °/s y 8 °/s² |
| Brazo, puente | 18 °/s (tope 20); alarga el tiempo si el error previsto pasa de 1.2° |
| Brazo, NXP | 24 °/s y 18 °/s²; para si un motor se separa más de 2.5° de la curva |
| Gripper | 0..81°; de abierto a cerrado ~3.4 s |
| Ruedas, Nav2 | 0.15 m/s (x, y), 0.5 rad/s |

## Colisiones del brazo

- MoveIt solo esquiva lo que está en la escena: agregar los objetos en RViz.
- Antes de mover, el puente revisa la curva que de verdad seguirá la NXP contra la escena (cada ≤ 1°). Si algo choca, no se mueve y dice con qué.
- Objetos que se muevan durante la trayectoria NO se detectan: paro físico.
- El modelo del robot NO tiene la pieza que lleva el gripper: dejar más margen.

## Si algo falla

| Mensaje | Qué hacer |
|---|---|
| `Falta arm_port` / `No existe ...` | revisar el puerto con la lista que muestra `start.sh` |
| `Otro programa tiene abierto ...` | cerrar ese programa (`fuser -v <puerto>`) |
| `Se cerro el puente de ruedas` | revisar USB y alimentación de la placa de ruedas |
| `La NXP tiene Tlaloc V2.3 ...` | grabar el proyecto Tlaloc_Cobot (V3.1) |
| `NXP en paro: M2 no siguio la referencia` | casi siempre la NXP no se reinició con el brazo en GUARDADO; si se repite: `vel:=12` |
| `La NXP esta bloqueada` | `./cobot.sh recover` |
| `Gripper: cerro hasta el tope sin sentir` | no había pieza o el umbral es alto: revisar con GRIP_FUERZA |
| `Gripper: NO INICIO (REVISAR SERVO/SENSOR)` | revisar cables PTB13/PTD1 y reiniciar la NXP |
| `tardaria XX s y el maximo es 60 s` | sliders de RViz en 1.0 o dividir el movimiento |
| `La NXP no contesta STATUS` | revisar USB y reiniciar la NXP (en GUARDADO) |
| `moma_bringup viene de ...` | `~/.bashrc` carga otro workspace; quitarlo o abrir una terminal nueva |
| `Start state ... in collision` (MoveIt) | el brazo toca algo en la escena; revisar objetos |
| `start point deviates from current robot state` | volver a dar Plan |
| Nav2 no llega a la meta | revisar que no haya obstáculos en el mapa de costos; la meta debe estar fuera de ellos |

## Contenido

```
start.sh               arranque de TODO el robot (revisa puertos, compila si hace falta, pide confirmar)
save_map.sh            guardar el mapa (con ./start.sh ... map corriendo) en maps/
cobot.sh / demo.sh     órdenes rápidas del brazo y gripper / rutinas de demo
demo_poses.yaml        posiciones y rutinas de la demo
nodes/
  arm_bridge.py        puente del brazo V5: trayectorias continuas + gripper
  arm_bridge_base.py   base del puente (telemetría, STOP, RECOVER)
  moma_horizontal.py   gripper horizontal a un punto (x, y, z)
tools/
  console.py           vista limpia de la terminal (la usa start.sh)
  cobot.py / demo.py   los usan cobot.sh y demo.sh
  moma_ir.py           mandar un punto a moma_horizontal desde la terminal
  terminal_nxp.py      órdenes directas a la NXP (calibrar gripper; start.sh APAGADO)
src/
  moma_chassis_description/   modelo del chasis con LiDAR e IMU
  moma_arm_description/       modelo del brazo
  moma_description/           robot completo: chasis + brazo + cámara
  moma_moveit_config/         MoveIt (grupo "brazo", pose "guardado")
  moma_wheels/                puente de ruedas: odometría + IMU
  moma_camera/                cámara + calibración
  moma_bringup/               launch único (moma.launch.py), Nav2, EKF, filtro del LiDAR, slam_toolbox y RViz
```

El firmware NO va aquí: brazo en el proyecto S32DS Tlaloc_Cobot; ruedas en Motores_AMR_IMU.

## Nombres nuevos (respecto a filiV5)

| Antes | Ahora |
|---|---|
| `./arrancar.sh` | `./start.sh` |
| `amr_description` | `moma_chassis_description` |
| `compa_fili_pc` | `moma_arm_description` |
| `moma_navigation` | `moma_wheels` + `moma_bringup` |
| `moma_camara` | `moma_camera` |
| robot `COMPA_FILI_COMPLETOURDF` | `moma` |
| `moma_moveit_bridge_V5.py` / `_base.py` | `nodes/arm_bridge.py` / `nodes/arm_bridge_base.py` |
| `amr_bridge` | `wheel_bridge` |
| `nav2_sim.yaml` | `nav2_params.yaml` |
| `herramientas/`, `nodos/` | `tools/`, `nodes/` |
| `demo_posiciones.yaml` | `demo_poses.yaml` |
| `moma_V5.launch.py` | `ros2 launch moma_bringup moma.launch.py` (lo llama start.sh) |

Sin cambio: joints (`Joint_0`..`Joint_3`), frames (`base_link`, `amr_base_link`, ...), tópicos y servicios
(`/cobot/stop`, `/gripper/abrir`, `/moma/objetivo`, ...).

## Pendiente

- Probar el robot completo con este arranque.
- Navegar con el mapa guardado (localización); hoy Nav2 trabaja sin mapa, solo con odometría.
- Detección del cilindro con la cámara.
