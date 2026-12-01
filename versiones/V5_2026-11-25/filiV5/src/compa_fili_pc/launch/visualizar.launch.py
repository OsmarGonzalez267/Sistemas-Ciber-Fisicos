"""Lanza el cobot en RViz 2 con sliders, sin mover motores reales."""
from pathlib import Path

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, OpaqueFunction
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def iniciar_robot(context, *args, **kwargs):
    modelo = LaunchConfiguration('modelo').perform(context)
    rutas = {
        'alineado': 'COMPA_FILI_ALINEADO.urdf',
        'original': 'COMPA_FILI_ORIGINAL.urdf',
    }
    if modelo not in rutas:
        raise ValueError('modelo debe ser alineado u original')
    share = Path(get_package_share_directory('compa_fili_pc'))
    descripcion = (share / 'urdf' / rutas[modelo]).read_text(encoding='utf-8')
    # Resolver las rutas STL localmente para RViz.
    import re
    descripcion = re.sub(
        r'package://[^/]+/meshes/',
        (share / 'meshes').as_uri() + '/',
        descripcion
    )


    return [
        Node(
            package='robot_state_publisher',
            executable='robot_state_publisher',
            name='robot_state_publisher',
            output='screen',
            parameters=[{'robot_description': descripcion}],
        ),
        Node(
            package='joint_state_publisher_gui',
            executable='joint_state_publisher_gui',
            name='joint_state_publisher_gui',
            output='screen',
            parameters=[{'robot_description': descripcion}],
        ),
        Node(
            package='rviz2',
            executable='rviz2',
            name='rviz2',
            output='screen',
            arguments=['-d', str(share / 'rviz' / 'visualizar.rviz')],
        ),
    ]


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument('modelo', default_value='alineado',
                              description='alineado (ajustes visuales previos) u original (exportacion SolidWorks)'),
        OpaqueFunction(function=iniciar_robot),
    ])
