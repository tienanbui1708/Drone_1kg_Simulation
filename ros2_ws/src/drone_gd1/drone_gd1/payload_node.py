"""payload_node: dich vu /drone_gd1/drop tha tai mot lan.

- Servo: lenh MAVLink DO_SET_SERVO 5 1900 qua cong SERIAL2 cua SITL (tcp 5763).
  ArduPilot DDS chua co dich vu dieu khien servo nen dung MAVLink cho rieng viec nay.
- Gazebo (use_gazebo=true): thao khop DetachableJoint de khoi tai 1 kg roi that.
- Phat /drone_gd1/payload_state (dang_giu | da_tha) va /drone_gd1/thst_hover
  (MOT_THST_HOVER doc qua cung ket noi MAVLink) cho monitor_node.
- Phat /drone_gd1/ap_status [che do, armed] tu HEARTBEAT: nguon du phong cho firmware 4.6 chua co /ap/status
  (ban 4.7.2 dang ghim co san /ap/status).
  Dung chung ket noi 5763 vi SITL chi nhan mot ket noi moi cong, con 5762 de cho tram mp_relay (5780).
"""
import os
import subprocess
import threading
import time

os.environ.setdefault("MAVLINK20", "1")

import rclpy  # noqa: E402
from pymavlink import mavutil  # noqa: E402
from rclpy.node import Node  # noqa: E402
from std_msgs.msg import Float32, String, UInt8MultiArray  # noqa: E402
from std_srvs.srv import Trigger  # noqa: E402

from .ap import STATUS_DU_PHONG  # noqa: E402


class PayloadNode(Node):
    def __init__(self):
        super().__init__("payload_node")
        self.url = self.declare_parameter("mavlink_url", "tcp:127.0.0.1:5763").value
        self.kenh = self.declare_parameter("servo_kenh", 5).value
        self.pwm = self.declare_parameter("pwm_tha", 1900).value
        self.use_gz = self.declare_parameter("use_gazebo", False).value
        self.topic = self.declare_parameter("detach_topic", "/tarot650/payload/detach").value
        if isinstance(self.use_gz, str):
            self.use_gz = self.use_gz.lower() == "true"
        self.da_tha = False
        self.lock = threading.Lock()
        self.mav = None
        self.ack = None
        self.pub_state = self.create_publisher(String, "/drone_gd1/payload_state", 10)
        self.pub_hover = self.create_publisher(Float32, "/drone_gd1/thst_hover", 10)
        self.pub_status = self.create_publisher(UInt8MultiArray, STATUS_DU_PHONG, 10)
        self.create_service(Trigger, "/drone_gd1/drop", self._drop)
        self.create_timer(1.0, self._tick)
        threading.Thread(target=self._mav_loop, daemon=True).start()
        self.get_logger().info(f"payload_node: servo{self.kenh} qua {self.url}, gazebo={self.use_gz}")

    def _mav_loop(self):
        while rclpy.ok():
            if self.mav is None:
                try:
                    m = mavutil.mavlink_connection(self.url, source_system=253, retries=1)
                    m.wait_heartbeat(timeout=10)
                    self.mav = m
                    self.get_logger().info("Da noi MAVLink toi FC")
                except Exception as e:  # noqa: BLE001
                    self.get_logger().warn(f"Chua noi duoc {self.url}: {e}")
                    time.sleep(2)
                    continue
            try:
                msg = self.mav.recv_match(type=["COMMAND_ACK", "PARAM_VALUE", "HEARTBEAT"], blocking=True, timeout=0.5)
            except Exception:  # noqa: BLE001
                self.mav = None
                continue
            if msg is None:
                continue
            if msg.get_type() == "COMMAND_ACK" and msg.command == mavutil.mavlink.MAV_CMD_DO_SET_SERVO:
                self.ack = msg.result
            elif (msg.get_type() == "HEARTBEAT" and msg.get_srcComponent() == 1
                  and msg.type != mavutil.mavlink.MAV_TYPE_GCS):
                armed = 1 if msg.base_mode & mavutil.mavlink.MAV_MODE_FLAG_SAFETY_ARMED else 0
                self.pub_status.publish(UInt8MultiArray(data=[msg.custom_mode & 0xFF, armed]))
            elif msg.get_type() == "PARAM_VALUE" and msg.param_id == "MOT_THST_HOVER":
                self.pub_hover.publish(Float32(data=float(msg.param_value)))

    def _tick(self):
        self.pub_state.publish(String(data="da_tha" if self.da_tha else "dang_giu"))
        if self.mav is not None:
            with self.lock:
                self.mav.mav.param_request_read_send(self.mav.target_system, self.mav.target_component,
                                                     b"MOT_THST_HOVER", -1)

    def _servo(self):
        if self.mav is None:
            return False
        self.ack = None
        with self.lock:
            self.mav.mav.command_long_send(self.mav.target_system, self.mav.target_component,
                                           mavutil.mavlink.MAV_CMD_DO_SET_SERVO, 0, self.kenh, self.pwm,
                                           0, 0, 0, 0, 0)
        t0 = time.time()
        while self.ack is None and time.time() - t0 < 3:
            time.sleep(0.05)
        return self.ack == mavutil.mavlink.MAV_RESULT_ACCEPTED

    def _gazebo(self):
        r = subprocess.run(["gz", "topic", "-t", self.topic, "-m", "gz.msgs.Empty", "-p", ""],
                           capture_output=True, text=True, timeout=10)
        return r.returncode == 0

    def _drop(self, req, res):
        if self.da_tha:
            res.success = False
            res.message = "Tai da duoc tha truoc do"
            return res
        t0 = time.time()
        servo_ok = self._servo()
        parts = [f"servo{self.kenh}={'OK' if servo_ok else 'LOI'}"]
        ok = servo_ok
        if self.use_gz:
            gz_ok = self._gazebo()
            parts.insert(0, f"gazebo={'OK' if gz_ok else 'LOI'}")
            ok = ok and gz_ok
        self.da_tha = True
        res.success = ok
        res.message = ", ".join(parts)
        self.get_logger().info(f"THA TAI: {res.message} ({time.time() - t0:.2f} s)")
        self.pub_state.publish(String(data="da_tha"))
        return res


def main():
    rclpy.init()
    node = PayloadNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    node.destroy_node()
    if rclpy.ok():
        rclpy.shutdown()


if __name__ == "__main__":
    main()
