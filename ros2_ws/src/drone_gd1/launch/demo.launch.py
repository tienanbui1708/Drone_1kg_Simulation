"""Demo Tang 3: demo_node + payload_node (payload_node phat trang thai FC du phong cho firmware chua co /ap/status).

    ros2 launch drone_gd1 demo.launch.py
"""
from launch import LaunchDescription
from launch.actions import EmitEvent, RegisterEventHandler
from launch.event_handlers import OnProcessExit
from launch.events import Shutdown
from launch_ros.actions import Node


def generate_launch_description():
    demo = Node(package="drone_gd1", executable="demo_node", name="demo_node", output="screen")
    status = Node(package="drone_gd1", executable="payload_node", name="payload_node", output="screen")
    return LaunchDescription([
        status, demo,
        RegisterEventHandler(OnProcessExit(target_action=demo,
                                           on_exit=[EmitEvent(event=Shutdown(reason="demo xong"))])),
    ])
