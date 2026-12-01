"""Lanza todo el sistema MoMa (puente NXP + MoveIt 2 + RViz) en una sola terminal.

Uso (en la NUC):
    cd ~/moma_final_ws/Fili
    source /opt/ros/jazzy/setup.bash
    source install/setup.bash
    ros2 launch ./moma_todo.launch.py

Ctrl+C cierra todo. Si el puente se cae, se apaga todo el sistema.
"""
import os

from launch import LaunchDescription
from launch.actions import (EmitEvent, ExecuteProcess, IncludeLaunchDescription,
                            LogInfo, RegisterEventHandler, TimerAction)
from launch.event_handlers import OnProcessExit
from launch.events import Shutdown
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import PathJoinSubstitution
from launch_ros.substitutions import FindPackageShare

# URDF/MoveIt del equipo 2 (compa_fili_pc + compa_fili_moveit_config).
# Para regresar al anterior: PKG = 'compa_fili_completo_moveit_config', GRUPO = 'cobot_arm',
# MARCO = 'world' y quitar static_virtual_joint_tfs.
PKG = 'compa_fili_moveit_config'
GRUPO = 'brazo'          # grupo de planeacion del SRDF
MARCO = 'base_link'      # raiz del URDF (world solo existe como joint virtual de MoveIt)
WS = os.path.dirname(os.path.abspath(__file__))   # carpeta de este launch (sirve con cualquier nombre)
PUENTE = os.path.join(WS, 'moma_moveit_bridge.py')
HORIZONTAL = os.path.join(WS, 'moma_horizontal.py')
RVIZ_MOMA = os.path.join(WS, 'moma_equipo2.rviz')   # si existe, RViz abre con esta configuracion


def incluir(nombre, args=None):
    return IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            PathJoinSubstitution([FindPackageShare(PKG), 'launch', nombre])),
        launch_arguments=(args or {}).items())


def generate_launch_description():
    # 1) Puente: unico dueno de /dev/ttyACM0. -u = imprime sin buffer.
    puente = ExecuteProcess(cmd=['python3', '-u', PUENTE],
                            name='moma_bridge', output='screen')

    # 2) Seguridad: si el puente muere, se apaga todo el sistema.
    apagar_si_cae = RegisterEventHandler(OnProcessExit(
        target_action=puente,
        on_exit=[LogInfo(msg='[SEGURIDAD] Puente terminado -> apagando todo'),
                 EmitEvent(event=Shutdown(reason='puente caido'))]))

    # 3) El resto arranca 4 s despues, cuando la NXP ya contesto.
    rviz_args = {'rviz_config': RVIZ_MOMA} if os.path.isfile(RVIZ_MOMA) else None
    horizontal = ExecuteProcess(cmd=['python3', '-u', HORIZONTAL, '--ros-args',
                                     '-p', f'planning_group:={GRUPO}',
                                     '-p', f'frame:={MARCO}'],
                                name='moma_horizontal', output='screen')
    resto = TimerAction(period=4.0, actions=[
        incluir('static_virtual_joint_tfs.launch.py'),   # TF world -> base_link
        incluir('rsp.launch.py'),
        incluir('move_group.launch.py'),
        incluir('moveit_rviz.launch.py', rviz_args),
        horizontal,   # objetivos x,y,z con gripper horizontal (RViz y moma_ir.py)
    ])

    return LaunchDescription([puente, apagar_si_cae, resto])
