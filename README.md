# Sistemas Ciberfísicos — Cobot MoMa

**MoMa** (*Mobile Manipulator*) es el robot del reto de la Concentración en Sistemas Ciberfísicos
(MR3005C, 7.º semestre, Tec de Monterrey Guadalajara, ago–dic 2026): un brazo colaborativo de 4 grados de libertad
con gripper, montado sobre un AGV omnidireccional con ruedas mecanum, LiDAR, IMU y cámara.

El robot va solo a una mesa, encuentra la pieza con la cámara, la agarra, la lleva a otro punto y la deja.

En este repositorio está todo el proyecto:

- **El software final del robot** ([`MOMA_FILI/`](MOMA_FILI)), que corre en la NUC.
- **El firmware del brazo** ([`firmware/`](firmware)), que corre en la NXP.
- **Todas las versiones** por las que pasó ([`versiones/`](versiones)).
- **La gestión del reto**: planeación, compras, fabricación y calidad ([`proyecto-reto/`](proyecto-reto)).

---

## Contenido

1. [Estado](#estado-2026-11-30)
2. [Cómo funciona el robot](#cómo-funciona-el-robot)
3. [Qué hay en el repositorio](#qué-hay-en-el-repositorio)
4. [Arranque rápido](#arranque-rápido)
5. [La rutina completa](#la-rutina-completa)
6. [Versiones](#versiones)
7. [Datos del brazo](#datos-del-brazo)
8. [Gestión del reto](#gestión-del-reto)
9. [Reglas del repositorio](#reglas-del-repositorio)

---

## Estado (2026-11-30)

| Parte | Estado |
|---|---|
| Brazo de 4 GDL con MoveIt 2 (trayectorias continuas, límites, colisiones) | ✅ funciona en el robot |
| Gripper (servo + sensor de fuerza, detecta si agarró la pieza) | ✅ funciona en el robot |
| Paro de emergencia NC (PTA17) + botón RECOVER (PTB20) | ✅ probado |
| Gripper horizontal a un punto X Y Z del chasis (`moma_horizontal`) | ✅ funciona |
| Ruedas mecanum + Nav2 (MPPI omnidireccional) + EKF con IMU | ✅ funciona en el robot |
| Mapa del laboratorio (slam_toolbox) | ✅ `mapa_laboratorio` |
| Ubicarse y navegar sobre el mapa (AMCL) | ✅ probado |
| Detectar la pieza con la cámara (YOLO11n) y agarrarla | ✅ probado; acercamiento en línea recta nuevo, en pruebas |
| Rutina completa: ir a la mesa → buscar → agarrar → llevar → dejar → regresar | 🧪 en pruebas (`./ruta.sh`) |

<p align="center"><img src="docs/mapa_laboratorio.png" width="560" alt="Mapa del laboratorio hecho con slam_toolbox"><br>
<sub>mapa_laboratorio: 11.8 × 7.4 m, 5 cm por pixel</sub></p>

---

## Cómo funciona el robot

Todo lo de alto nivel corre en una **NUC** con Ubuntu 24.04 y ROS 2 Jazzy. Esta habla por USB con dos tarjetas
que mueven los motores: la del brazo y la de las ruedas.

```
            ┌──────────── NUC (Ubuntu 24.04 · ROS 2 Jazzy) ────────────┐
 RViz ──────┤ MoveIt 2 ─ puente del brazo (arm_bridge.py) ─────────────┼─ UART 115200 ─ NXP FRDM-A-S32K344 (Tlaloc V3.1-NC)
            │                                                          │                 ├─ CAN ─ 4 motores GIM8108
            │                                                          │                 ├─ PWM ─ servo del gripper
            │                                                          │                 ├─ ADC ─ sensor de fuerza MF01
            │                                                          │                 └─ paro NC PTA17 · RECOVER PTB20
            │ Nav2 ─ /cmd_vel ─ puente de ruedas (wheel_bridge) ───────┼─ UART 230400 ─ Tlaloc de ruedas ─ 4 mecanum + IMU
            │ EKF · AMCL / slam_toolbox · filtro del LiDAR ── RPLIDAR A1│
            │ part_detector (YOLO, onnxruntime) ── cámara C270          │
            └──────────────────────────────────────────────────────────┘
```

| Bloque | Qué hace |
|---|---|
| **Brazo** | MoveIt 2 planea la trayectoria completa y el puente la manda entera a la NXP, que la sigue con los 4 motores por CAN. La NXP también mueve el gripper y lee el sensor de fuerza para saber si la pieza quedó agarrada. |
| **`moma_horizontal`** | Recibe un punto X Y Z (en metros, desde el centro del chasis) y calcula los ángulos para que el gripper llegue a ese punto **horizontal**. Es lo que usa la visión para agarrar. |
| **Ruedas** | El puente de ruedas convierte `/cmd_vel` en velocidades para las 4 mecanum y regresa la odometría y la IMU. Un EKF junta las dos para saber cuánto se movió el robot. |
| **Mapa y navegación** | Con slam_toolbox se hizo el mapa del laboratorio. Al trabajar, AMCL compara lo que ve el LiDAR con ese mapa para saber dónde está el robot, y Nav2 planea y sigue la ruta a la meta esquivando obstáculos. |
| **Visión** | La cámara C270 va en el brazo. Con el brazo quieto, YOLO11n (ONNX en CPU) detecta la pieza en varias imágenes y calcula su posición en 3D respecto al chasis. |
| **Seguridad** | El paro es **normalmente cerrado**: si se presiona, se corta o se suelta el cable, el brazo se detiene. Para seguir, botón RECOVER o `./cobot.sh recover`. |

### Cómo agarra la pieza

1. El brazo va a la pose `busqueda` (la cámara mira hacia el lado derecho del robot).
2. La visión encuentra la pieza y da su punto X Y Z.
3. Se abre el gripper y el brazo va al **pre-agarre**: horizontal, 15 cm antes de la pieza, alineado con ella.
4. Avanza en **línea recta** hacia la pieza en tramos de 3 cm, para no barrerla de lado ni tirarla.
5. Cierra el gripper. Si el sensor de fuerza no marca nada, no hay pieza y se detiene.
6. Levanta 5 cm y pasa a la pose de `transporte`.

---

## Qué hay en el repositorio

```
MOMA_FILI/            ★ VERSIÓN FINAL. Workspace de ROS 2 que corre en la NUC (~/MOMA_FILI). Ver su README.
firmware/
  Tlaloc_Cobot/       proyecto de S32 Design Studio del firmware final del brazo + gripper (Tlaloc V3.1-NC)
  Tlaloc_V3.1-NC.elf  el mismo firmware ya compilado, para grabarlo directo
  README.md           cómo grabarlo, conexiones y protocolo
versiones/            cada versión tal como quedó ese día (ver la tabla de versiones)
proyecto-reto/        gestión del reto: planeación, proveeduría, compras, fabricación, calidad, entregas
herramientas/         ERP del reto (órdenes de compra y fabricación) y tablero de avance
cad/                  CAD: motor GIM8108, chasis del AGV (Diseño Chasis AGV.zip) y ROBOT_UR2.zip
docs/                 imágenes de este README
```

Dentro de `MOMA_FILI/`:

| Archivo | Para qué |
|---|---|
| `start.sh` | arranca **todo** el robot: revisa puertos, compila si hace falta y pide confirmar |
| `cobot.sh` | órdenes rápidas: `estado`, `recover`, `stop`, `abrir`, `cerrar`, `pinza` |
| `demo.sh` | posiciones guardadas del brazo (`demo_poses.yaml`): ir, grabar y rutinas |
| `vision.sh` | buscar la pieza y agarrarla paso a paso, con una tecla por paso |
| `ruta.sh` | rutina completa: navegar + buscar + agarrar + llevar + dejar |
| `estaciones.yaml` | dónde se para el chasis en el mapa para cada parte de la rutina |
| `save_map.sh` | guardar un mapa nuevo |
| `src/` | paquetes de ROS 2: modelo del robot, MoveIt, ruedas, cámara, visión y el launch único (`moma_bringup`) |
| `nodes/` | puente del brazo y `moma_horizontal` |
| `tools/` | los programas que usan los `.sh` |
| `maps/` | mapas guardados |

---

## Arranque rápido

**Antes de encender:**

1. Brazo en **GUARDADO**, apoyado en sus topes, y nada entre los dedos del gripper.
2. Reiniciar la NXP del brazo. No tiene posición absoluta: toma la posición en la que arranca como GUARDADO.
3. Encender la placa de ruedas con el robot **quieto** (la IMU se calibra los primeros 5 s).
4. Batería cargada. Con menos de ~22 V en reposo, la RoboClaw marca error (LED rojo) al acelerar.

**Arrancar** (en la NUC, desde una terminal del escritorio, porque RViz no abre por SSH):

```bash
cd ~/MOMA_FILI
./start.sh build      # solo la primera vez o después de cambiar src/
./start.sh arm_port:=/dev/serial/by-id/<NXP brazo> wheel_port:=/dev/serial/by-id/<Tlaloc ruedas> \
           camera_device:=/dev/video0 map_name:=mapa_laboratorio
```

**Ubicar el robot en el mapa:** en RViz, con el *Fixed Frame* en `map`, usar **2D Pose Estimate**: dar clic donde está
el robot y arrastrar hacia donde mira. Queda bien cuando los puntos del LiDAR caen encima de las paredes del mapa.

**Probar por partes** (otra terminal, `cd ~/MOMA_FILI`):

| Comando | Qué hace |
|---|---|
| `./cobot.sh estado` | estado del brazo y del gripper |
| `./demo.sh ir busqueda` | brazo a la pose de búsqueda |
| `python3 tools/moma_ir.py X Y Z --ver` | vista previa del gripper horizontal en un punto (sin `--ver` lo ejecuta) |
| `./vision.sh` | buscar y agarrar la pieza paso a paso |

Todo el detalle (opciones de `start.sh`, RViz, mapeo, calibrar el gripper, seguridad y errores comunes) está en
[`MOMA_FILI/README.md`](MOMA_FILI/README.md). El del firmware, en [`firmware/README.md`](firmware/README.md).

---

## La rutina completa

`./ruta.sh` une todo. El chasis navega con Nav2 sobre el mapa y el brazo trabaja en cada estación:

```
guardado → ir a "recoger" → buscar y agarrar la pieza → ir a "dejar" → dejar la pieza → regresar a "inicio"
```

**1. Grabar las estaciones** (una sola vez, con el robot ya ubicado en el mapa). Se lleva el chasis a cada lugar
y se guarda:

```bash
./ruta.sh grabar inicio
./ruta.sh grabar recoger     # lado DERECHO del robot hacia la mesa, a unos 40–55 cm de la pieza
./ruta.sh grabar dejar
```

**2. Grabar las poses del brazo** que usa la rutina (`guardado` y `busqueda` ya vienen):

```bash
./demo.sh grabar dejar        # con el brazo en la posición para soltar la pieza
./demo.sh ir guardado && ./demo.sh grabar transporte
```

**3. Revisar y probar por partes:**

```bash
./ruta.sh lista               # qué está grabado y qué falta
./ruta.sh ir recoger          # solo navegar
./ruta.sh recoger             # solo el brazo: buscar y agarrar ahí mismo
./ruta.sh ir dejar
./ruta.sh dejar
./ruta.sh ir inicio
```

**4. Rutina completa:** `./ruta.sh`

Antes de mover algo pide escribir `SI`. **Ctrl+C** cancela la navegación y detiene el brazo (después,
`./cobot.sh recover`). Si un paso falla (no encuentra la pieza, el gripper cierra vacío o Nav2 no llega), la rutina
se detiene y el robot se queda donde está.

---

## Versiones

| Versión | Fecha | Qué trajo |
|---|---|---|
| [V1](versiones/V1_2026-11-19) | 2026-11-19 | Primer MoveIt → NXP: puente UART, paro PTA17, arranque desde GUARDADO, velocidad sincronizada |
| [V3](versiones/V3_2026-11-24) | 2026-11-23 | `filiV3`: trayectorias **continuas** (se manda toda la trayectoria y la NXP la sigue), modo SIM/REAL, Tlaloc V2.2. Probado en el robot |
| [V4](versiones/V4_2026-11-24) | 2026-11-24 | `filiV4`: ajuste de velocidad cada 30–60 ms, trayectorias seguidas sin desbloquear, demo con posiciones, Tlaloc V2.3 |
| [V5](versiones/V5_2026-11-25) | 2026-11-25 | Brazo **y gripper** en una sola NXP: Tlaloc V3.0/V3.1 (histéresis, detecta la pieza), `filiV5`, simulador del firmware en PC |
| [V6](versiones/V6_2026-11-27) | 2026-11-27 | Objetivos X Y Z con el gripper horizontal desde el centro del chasis (`moma_horizontal`, `moma_ir`) |
| [V7](versiones/V7_2026-11-29) | 2026-11-29 | Tlaloc V3.1-NC: paro normalmente cerrado (falla segura) + botón RECOVER |
| [V8](versiones/V8_2026-11-29_MOMA_FILI) | 2026-11-29 | `MOMA_FILI`: brazo integrado con la plataforma (ruedas, Nav2, LiDAR, IMU, cámara) en un solo `start.sh` |
| **[Final](MOMA_FILI)** | **2026-11-30** | V8 + mapa del laboratorio, navegación con AMCL, visión YOLO, agarre en línea recta y rutina completa (`ruta.sh`) |

No hubo una V2 guardada como carpeta. Cada carpeta de `versiones/` trae su `LEEME.txt` con los pasos de ese día.
Las versiones viejas usan la IP anterior de la NUC y otros nombres (`arrancar.sh`, `filiV5`, …): son historial y no
se usan para trabajar.

---

## Datos del brazo

| | M1 (Joint_0) | M2 (Joint_1) | M3 (Joint_2) | M4 (Joint_3) |
|---|---|---|---|---|
| GUARDADO (°) | 0 | −107.41 | +152.47 | −126.565 |
| Límites (°) | ±200 | −107.41 … 105.65 | −157.24 … 152.10 | −126.565 … 125 |

- La punta del gripper (`Tool_0`) está 25.5 cm delante de la muñeca (Joint_3).
- `moma_horizontal` sube 1.5 cm la Z pedida (`ajuste_z`) y no tiene desfase al frente (`avance_gripper = 0`).
- **Siempre reiniciar la NXP con el brazo en GUARDADO.**

---

## Gestión del reto

En [`proyecto-reto/`](proyecto-reto) está la parte de gestión del proyecto. Su [README](proyecto-reto/README.md)
explica la ruta crítica, cómo se nombran los archivos y cómo se usa el ERP.

| Carpeta | Qué hay |
|---|---|
| [`01-planeacion`](proyecto-reto/01-planeacion) | carta del proyecto, plan de dirección (PMBOK), plan de trabajo, preguntas al socio formador |
| [`02-proveeduria`](proyecto-reto/02-proveeduria) | catálogo de materiales (BOM con código ERP y tiempos de entrega) y fichas técnicas |
| [`03-compras`](proyecto-reto/03-compras) | órdenes de compra y su registro |
| [`04-fabricacion`](proyecto-reto/04-fabricacion) | [ficha técnica del AGV](proyecto-reto/04-fabricacion/ficha-tecnica-agv.md) (dimensiones, peso, carga, materiales, motores, batería), órdenes de fabricación, hojas viajeras, tolerancias, simulación FEA de la rueda mecanum |
| [`05-calidad`](proyecto-reto/05-calidad) | registro de controles y bitácora de evidencias |
| [`06-documentacion`](proyecto-reto/06-documentacion) | diagramas de la celda, tablero de avance, presentaciones |
| [`07-equipo`](proyecto-reto/07-equipo) | cómo trabaja el equipo |
| [`08-software`](proyecto-reto/08-software) | módulos de software planeados y ensayos de control con la NXP |
| [`09-entregas`](proyecto-reto/09-entregas) | entregas: actividad 5 y seguimiento/trazabilidad M3 |
| [`herramientas/`](herramientas) | `erp.py` (materiales, órdenes de compra y fabricación, hojas viajeras) y `avance.py` (tablero) |

Los scripts se corren desde la raíz del repo, por ejemplo `python herramientas/erp.py estado`
(requiere `pip install openpyxl`).

---

## Reglas del repositorio

- Es **público**: nada de contraseñas, tokens ni datos personales.
- No se suben `build/`, `install/`, `log/` ni `vision_env/` (ver `.gitignore`). Las mallas `.stl` de
  `src/*/meshes` **sí** van, porque sin ellas el URDF no abre.
- Los cambios al robot se hacen en `MOMA_FILI/`, con un mensaje de commit que diga qué cambió y por qué.
