"""ap_status_node: thay /ap/status khi firmware chua co (ArduPilot 4.6.3).

Doc HEARTBEAT cua FC qua MAVLink (mac dinh SERIAL1 cua SITL, tcp 5762) va phat
std_msgs/UInt8MultiArray [che do, armed] len /drone_gd1/ap_status. Chi doc, khong gui lenh bay.
"""
import threading
import time

import rclpy
from pymavlink import mavutil
from rclpy.node import Node
from std_msgs.msg import UInt8MultiArray

from .ap import STATUS_DU_PHONG


class ApStatusNode(Node):
    def __init__(self):
        super().__init__("ap_status_node")
        self.url = self.declare_parameter("mavlink_url", "tcp:127.0.0.1:5762").value
        self.pub = self.create_publisher(UInt8MultiArray, STATUS_DU_PHONG, 10)
        threading.Thread(target=self._loop, daemon=True).start()
        self.get_logger().info(f"ap_status_node: HEARTBEAT qua {self.url} -> {STATUS_DU_PHONG}")

    def _loop(self):
        mav = None
        while rclpy.ok():
            if mav is None:
                try:
                    mav = mavutil.mavlink_connection(self.url, source_system=252, retries=1)
                    self.get_logger().info("Da noi MAVLink toi FC")
                except Exception as e:  # noqa: BLE001
                    self.get_logger().warn(f"Chua noi duoc {self.url}: {e}")
                    time.sleep(2)
                    continue
            try:
                hb = mav.recv_match(type="HEARTBEAT", blocking=True, timeout=1.0)
            except Exception:  # noqa: BLE001
                mav = None
                continue
            if hb is None or hb.get_srcComponent() != 1 or hb.type == mavutil.mavlink.MAV_TYPE_GCS:
                continue
            armed = 1 if hb.base_mode & mavutil.mavlink.MAV_MODE_FLAG_SAFETY_ARMED else 0
            self.pub.publish(UInt8MultiArray(data=[hb.custom_mode & 0xFF, armed]))


def main():
    rclpy.init()
    node = ApStatusNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    node.destroy_node()
    rclpy.try_shutdown()


if __name__ == "__main__":
    main()
