"""demo_node: kiem tra chuoi SITL -> DDS -> ROS 2.
GUIDED, Arm, cat canh 10 m, treo 10 s, LAND. Moi lenh qua dich vu /ap/..., khong qua MAVLink.
"""
import sys
import time

import rclpy
from ardupilot_msgs.msg import Status
from ardupilot_msgs.srv import ArmMotors, ModeSwitch, Takeoff
from geographic_msgs.msg import GeoPoseStamped
from rclpy.node import Node

from .ap import GUIDED, LAND, QOS_AP


class Demo(Node):
    def __init__(self):
        super().__init__("demo_node")
        self.status = None
        self.geo = None
        self.create_subscription(Status, "/ap/status", lambda m: setattr(self, "status", m), QOS_AP)
        self.create_subscription(GeoPoseStamped, "/ap/geopose/filtered", lambda m: setattr(self, "geo", m), QOS_AP)
        self.mode = self.create_client(ModeSwitch, "/ap/mode_switch")
        self.arm = self.create_client(ArmMotors, "/ap/arm_motors")
        self.takeoff = self.create_client(Takeoff, "/ap/experimental/takeoff")

    def call(self, cli, req, timeout=5.0):
        if not cli.wait_for_service(timeout_sec=timeout):
            return None
        f = cli.call_async(req)
        rclpy.spin_until_future_complete(self, f, timeout_sec=timeout)
        return f.result()

    def wait(self, cond, timeout, what):
        t0 = time.time()
        while time.time() - t0 < timeout:
            rclpy.spin_once(self, timeout_sec=0.1)
            if cond():
                return True
        raise TimeoutError(what)

    def run(self):
        log = self.get_logger().info
        self.wait(lambda: self.status is not None and self.geo is not None, 60, "co /ap/status va geopose")
        log("TRANG_THAI GUIDED t=0")
        self.wait(lambda: self.call(self.mode, ModeSwitch.Request(mode=GUIDED)) is not None and
                  self.status.mode == GUIDED, 30, "vao GUIDED")
        log("TRANG_THAI ARM t=0")
        self.wait(lambda: (self.call(self.arm, ArmMotors.Request(arm=True)) is not None and self.status.armed)
                  or self.status.armed, 120, "Arm")
        h0 = self.geo.pose.position.altitude
        log("TRANG_THAI CAT_CANH t=0")
        self.call(self.takeoff, Takeoff.Request(alt=10.0))
        self.wait(lambda: self.geo.pose.position.altitude - h0 >= 9.5, 60, "len 10 m")
        log("TRANG_THAI TREO t=0")
        end = time.time() + 10
        while time.time() < end:
            rclpy.spin_once(self, timeout_sec=0.1)
        log("TRANG_THAI HA_CANH t=0")
        self.call(self.mode, ModeSwitch.Request(mode=LAND))
        self.wait(lambda: not self.status.armed, 120, "ha canh")
        log("TRANG_THAI XONG t=0")


def main():
    rclpy.init()
    node = Demo()
    rc = 0
    try:
        node.run()
    except Exception as e:  # noqa: BLE001
        node.get_logger().error(f"Demo loi: {e}")
        rc = 1
    node.destroy_node()
    rclpy.shutdown()
    sys.exit(rc)


if __name__ == "__main__":
    main()
