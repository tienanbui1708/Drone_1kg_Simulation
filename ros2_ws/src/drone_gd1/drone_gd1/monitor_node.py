"""monitor_node: theo doi pin, ga treo, do cao; ghi monitor.csv va phat canh bao.

Phat /drone_gd1/telemetry (JSON, 1 Hz) va /drone_gd1/warning (khi co canh bao moi).
Luu y: MOT_THST_HOVER la gia tri ArduPilot tu hoc, thay doi cham; khi dang cho tai no co the
chua phan anh tai (xem ghi chu trong README), nen canh bao ga treo chi mang tinh tham khao.
"""
import csv
import json
import math
import os
import time

import rclpy
from ardupilot_msgs.msg import Status
from geographic_msgs.msg import GeoPoseStamped
from geometry_msgs.msg import TwistStamped
from rclpy.node import Node
from sensor_msgs.msg import BatteryState
from std_msgs.msg import Float32, String

from .ap import QOS_AP, TEN_MODE, ne_tu

COT = ["t", "mode", "armed", "bac_m", "dong_m", "cao_m", "toc_do_m_s", "pin_v", "pin_a", "pin_pct",
       "thst_hover", "mission", "tai"]


class MonitorNode(Node):
    def __init__(self):
        super().__init__("monitor_node")
        self.pin_cb = self.declare_parameter("pin_canh_bao_pct", 30.0).value
        self.ga_cb = self.declare_parameter("ga_treo_canh_bao", 0.50).value
        self.ga_qt = self.declare_parameter("ga_treo_qua_tai", 0.60).value
        self.tran = self.declare_parameter("tran_m", 30.0).value
        out_dir = self.declare_parameter("out_dir", "/tmp").value
        self.geo = self.status = self.batt = self.twist = None
        self.hover = float("nan")
        self.mission = ""
        self.tai = ""
        self.home = None
        self.warn_active = set()
        self.t0 = time.time()
        os.makedirs(out_dir, exist_ok=True)
        self.f = open(os.path.join(out_dir, "monitor.csv"), "w", newline="")
        self.w = csv.DictWriter(self.f, fieldnames=COT)
        self.w.writeheader()
        self.create_subscription(GeoPoseStamped, "/ap/geopose/filtered", lambda m: setattr(self, "geo", m), QOS_AP)
        self.create_subscription(Status, "/ap/status", self._on_status, QOS_AP)
        self.create_subscription(BatteryState, "/ap/battery", lambda m: setattr(self, "batt", m), QOS_AP)
        self.create_subscription(TwistStamped, "/ap/twist/filtered", lambda m: setattr(self, "twist", m), QOS_AP)
        self.create_subscription(Float32, "/drone_gd1/thst_hover", lambda m: setattr(self, "hover", m.data), 10)
        self.create_subscription(String, "/drone_gd1/mission_state", lambda m: setattr(self, "mission", m.data), 10)
        self.create_subscription(String, "/drone_gd1/payload_state", lambda m: setattr(self, "tai", m.data), 10)
        self.pub_tel = self.create_publisher(String, "/drone_gd1/telemetry", 10)
        self.pub_warn = self.create_publisher(String, "/drone_gd1/warning", 10)
        self.create_timer(1.0, self._tick)

    def _on_status(self, m):
        if self.status is not None and not self.status.armed and m.armed and self.geo is not None:
            p = self.geo.pose.position
            self.home = (p.latitude, p.longitude, p.altitude)
        self.status = m

    def _canh_bao(self, ma, dk, text):
        if dk and ma not in self.warn_active:
            self.warn_active.add(ma)
            self.pub_warn.publish(String(data=f"{ma}: {text}"))
            self.get_logger().warn(f"CANH BAO {ma}: {text}")
        elif not dk:
            self.warn_active.discard(ma)

    def _tick(self):
        row = {k: "" for k in COT}
        row["t"] = round(time.time() - self.t0, 1)
        row["thst_hover"] = round(self.hover, 3) if not math.isnan(self.hover) else ""
        row["mission"] = self.mission
        row["tai"] = self.tai
        if self.status is not None:
            row["mode"] = TEN_MODE.get(self.status.mode, self.status.mode)
            row["armed"] = int(self.status.armed)
        if self.geo is not None:
            p = self.geo.pose.position
            if self.home is None:
                self.home = (p.latitude, p.longitude, p.altitude)
            n, e = ne_tu(self.home[0], self.home[1], p.latitude, p.longitude)
            row["bac_m"], row["dong_m"] = round(n, 1), round(e, 1)
            row["cao_m"] = round(p.altitude - self.home[2], 2)
        if self.twist is not None:
            v = self.twist.twist.linear
            row["toc_do_m_s"] = round(math.hypot(v.x, v.y), 2)
        if self.batt is not None:
            row["pin_v"] = round(self.batt.voltage, 2)
            row["pin_a"] = round(self.batt.current, 2)
            row["pin_pct"] = round(self.batt.percentage * 100, 1)
            self._canh_bao("PIN_THAP", row["pin_pct"] < self.pin_cb, f"pin con {row['pin_pct']}%")
        if row["thst_hover"] != "":
            self._canh_bao("GA_TREO_CAO", self.hover >= self.ga_cb, f"MOT_THST_HOVER = {self.hover:.2f}")
            self._canh_bao("QUA_TAI", self.hover >= self.ga_qt, f"MOT_THST_HOVER = {self.hover:.2f}")
        if row["cao_m"] != "":
            self._canh_bao("VUOT_TRAN", row["cao_m"] > self.tran, f"cao {row['cao_m']} m > {self.tran} m")
        self.w.writerow(row)
        self.f.flush()
        self.pub_tel.publish(String(data=json.dumps(row, ensure_ascii=False)))

    def destroy_node(self):
        self.f.close()
        super().destroy_node()


def main():
    rclpy.init()
    node = MonitorNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    node.destroy_node()
    if rclpy.ok():
        rclpy.shutdown()


if __name__ == "__main__":
    main()
