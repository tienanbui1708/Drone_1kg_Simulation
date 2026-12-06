"""Mission chuan bang 3 node: mission_node, payload_node, monitor_node.

    ros2 launch drone_gd1 mission.launch.py use_gazebo:=true out_dir:=/duong/dan
"""
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, EmitEvent, RegisterEventHandler
from launch.event_handlers import OnProcessExit
from launch.events import Shutdown
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    cfg = os.path.join(get_package_share_directory("drone_gd1"), "config", "mission.yaml")
    use_gz = LaunchConfiguration("use_gazebo")
    out_dir = LaunchConfiguration("out_dir")
    mission = Node(package="drone_gd1", executable="mission_node", name="mission_node",
                   parameters=[cfg], output="screen")
    payload = Node(package="drone_gd1", executable="payload_node", name="payload_node",
                   parameters=[cfg, {"use_gazebo": use_gz}], output="screen")
    status = Node(package="drone_gd1", executable="ap_status_node", name="ap_status_node", output="screen")
    monitor = Node(package="drone_gd1", executable="monitor_node", name="monitor_node",
                   parameters=[cfg, {"out_dir": out_dir}], output="screen")
    return LaunchDescription([
        DeclareLaunchArgument("use_gazebo", default_value="false"),
        DeclareLaunchArgument("out_dir", default_value="/tmp"),
        status, mission, payload, monitor,
        # mission_node xong (XONG hoac HUY) thi tat ca launch
        RegisterEventHandler(OnProcessExit(target_action=mission,
                                           on_exit=[EmitEvent(event=Shutdown(reason="mission xong"))])),
    ])
