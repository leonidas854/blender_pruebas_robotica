"""UDP -> JointState -> robot_state_publisher -> RViz (modelo didáctico)."""
from pathlib import Path
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, ExecuteProcess, RegisterEventHandler, EmitEvent
from launch.event_handlers import OnProcessExit
from launch.events import Shutdown
from launch.conditions import IfCondition
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node

ROOT=Path(__file__).resolve().parents[2]

def generate_launch_description():
    bridge=ExecuteProcess(cmd=['/usr/bin/python3',str(ROOT/'src/camino_1/ros2_bridge.py'),
        '--ros','--port',LaunchConfiguration('port'),'--status',LaunchConfiguration('status')],output='screen')
    rviz=Node(package='rviz2',executable='rviz2',arguments=['-d',str(ROOT/'config/ros2/viajero.rviz')],
              condition=IfCondition(LaunchConfiguration('rviz')),output='screen')
    return LaunchDescription([
        DeclareLaunchArgument('port',default_value='5006'),
        DeclareLaunchArgument('rviz',default_value='true'),
        DeclareLaunchArgument('status',default_value=str(ROOT/'tmp/mocap/bridge_status.json')),
        Node(package='robot_state_publisher',executable='robot_state_publisher',
             parameters=[{'robot_description':(ROOT/'config/ros2/viajero_brazos.urdf').read_text(),
                          'publish_frequency':30.}],output='screen'),
        RegisterEventHandler(OnProcessExit(target_action=bridge,on_exit=[EmitEvent(event=Shutdown(reason='Puente terminado; revisar puerto UDP y entorno ROS2'))])),
        RegisterEventHandler(OnProcessExit(target_action=rviz,on_exit=[EmitEvent(event=Shutdown(reason='RViz cerrado'))])),
        bridge,rviz,
    ])
