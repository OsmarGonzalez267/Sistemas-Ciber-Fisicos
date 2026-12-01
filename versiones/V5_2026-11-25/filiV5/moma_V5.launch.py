#!/usr/bin/env python3
"""filiV5: MoMa completo (chasis + brazo + gripper) + MoveIt 2 + RViz + puente Tlaloc V5.

Normalmente se arranca con ./arrancar.sh (carga el workspace correcto y limpia la
salida). Argumentos:
  modo:=sim|real           sim = la NXP simula, NO manda CAN de movimiento (defecto)
  port:=auto|/dev/ttyACMx
  latch_final:=false|true  true = STOP + RECOVER manual al terminar cada trayectoria (defecto false)
  vel:=18.0                deg/s maximo por articulacion (tope 20)
  err_max:=1.2             deg, error de seguimiento maximo PREDICHO (la NXP para en 2.5)
  colision:=true|false     revisar la curva real contra la escena de MoveIt
"""
import glob
import os

from launch import LaunchDescription
from launch.actions import (DeclareLaunchArgument, EmitEvent, ExecuteProcess,
                            IncludeLaunchDescription, LogInfo, OpaqueFunction,
                            RegisterEventHandler, TimerAction)
from launch.event_handlers import OnProcessExit
from launch.events import Shutdown
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.substitutions import FindPackageShare

CARPETA = os.path.dirname(os.path.abspath(__file__))
NODOS = os.path.join(CARPETA, 'nodos')
PAQUETE = 'moma_moveit_config'


def incluir(archivo):
    return IncludeLaunchDescription(PythonLaunchDescriptionSource(
        PathJoinSubstitution([FindPackageShare(PAQUETE), 'launch', archivo])))


def arg(context, nombre):
    return LaunchConfiguration(nombre).perform(context).strip()


def booleano(context, nombre):
    v = arg(context, nombre).lower()
    if v not in ('true', 'false'):
        raise RuntimeError(f'{nombre} debe ser true o false (recibido: {v})')
    return v


def configurar(context):
    modo = arg(context, 'modo').lower()
    if modo not in ('sim', 'real'):
        raise RuntimeError('modo debe ser sim o real')
    port = arg(context, 'port')
    if port == 'auto':
        puertos = sorted(glob.glob('/dev/ttyACM*'))
        if len(puertos) != 1:
            raise RuntimeError(f'No hay un unico /dev/ttyACM* ({puertos}): usa port:=/dev/ttyACMx')
        port = puertos[0]
    if not os.path.exists(port):
        raise RuntimeError(f'No existe el puerto {port}')
    for archivo in ('moma_moveit_bridge_V5.py', 'moma_moveit_bridge_base.py', 'ruedas_tf.py'):
        if not os.path.isfile(os.path.join(NODOS, archivo)):
            raise RuntimeError(f'Falta nodos/{archivo}')
    real = modo == 'real'

    puente = ExecuteProcess(
        cmd=['python3', '-u', os.path.join(NODOS, 'moma_moveit_bridge_V5.py'), '--ros-args',
             '-p', f'port:={port}',
             '-p', f'trj_real:={"true" if real else "false"}',
             '-p', f'dry_run:={"false" if real else "true"}',
             '-p', f'trj_latch_final:={booleano(context, "latch_final")}',
             '-p', f'trj_check_colision:={booleano(context, "colision")}',
             '-p', f'trj_vel_deg_s:={float(arg(context, "vel"))}',
             '-p', f'trj_err_max_deg:={float(arg(context, "err_max"))}',
             '-p', 'planning_group:=brazo',
             '-p', 'auto_recover_estop:=false',
             '-p', 'stop_on_cancel:=true'],
        name='moma_bridge_v5', output='screen')
    # Si el puente se cae, se apaga todo: MoveIt no debe quedar mandando a nadie.
    seguridad = RegisterEventHandler(OnProcessExit(target_action=puente, on_exit=[
        LogInfo(msg='[SEGURIDAD] El puente V5 se cerro: apagando MoMa'),
        EmitEvent(event=Shutdown(reason='Puente V5 terminado'))]))
    ruedas = ExecuteProcess(cmd=['python3', '-u', os.path.join(NODOS, 'ruedas_tf.py')],
                            name='moma_ruedas', output='screen')
    return [
        puente, seguridad,
        TimerAction(period=2.0, actions=[incluir('rsp.launch.py'),
                                         incluir('static_virtual_joint_tfs.launch.py'),
                                         ruedas]),
        TimerAction(period=5.0, actions=[incluir('move_group.launch.py')]),
        TimerAction(period=9.0, actions=[incluir('moveit_rviz.launch.py')]),
    ]


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument('modo', default_value='sim'),
        DeclareLaunchArgument('port', default_value='auto'),
        DeclareLaunchArgument('latch_final', default_value='false'),
        DeclareLaunchArgument('vel', default_value='18.0'),
        DeclareLaunchArgument('err_max', default_value='1.2'),
        DeclareLaunchArgument('colision', default_value='true'),
        OpaqueFunction(function=configurar),
    ])
