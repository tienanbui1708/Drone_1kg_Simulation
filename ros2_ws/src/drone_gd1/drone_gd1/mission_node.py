"""mission_node: lai drone theo kich ban T1.5 hoan toan qua ROS 2.

CHO_DU_LIEU -> KIEM_TRA -> GUIDED -> ARM -> CAT_CANH -> BAY_TOI_D -> HA_XUONG -> THA_TAI -> CHO
-> LEN_LAI -> RTL -> CHO_HA_CANH -> XONG
Khi FC doi che do (failsafe hoac nguoi lai) trong luc node dang lai: NHUONG_QUYEN (ngung ra lenh),
cho drone ha canh roi ket thuc HUY.
"""
import math
import sys
import time

import rclpy
from ardupilot_msgs.msg import GlobalPosition, Status
from ardupilot_msgs.srv import ArmMotors, ModeSwitch, Takeoff
from geographic_msgs.msg import GeoPoseStamped
from rclpy.node import Node
from sensor_msgs.msg import BatteryState
from std_msgs.msg import String
from std_srvs.srv import Trigger

from .ap import GUIDED, QOS_AP, RTL, TEN_MODE, latlon_tu, ne_tu

# GlobalPosition: chi dung lat, lon, alt
MASK_CHI_VI_TRI = 8 | 16 | 32 | 64 | 128 | 256 | 1024 | 2048
FRAME_GLOBAL_REL_ALT = 6

DANG_LAI = {"CAT_CANH", "BAY_TOI_D", "HA_XUONG", "THA_TAI", "CHO", "LEN_LAI"}


class MissionNode(Node):
    def __init__(self):
        super().__init__("mission_node")
        p = self.declare_parameter
        self.d_bac = p("d_bac_m", 250.0).value
        self.d_dong = p("d_dong_m", 0.0).value
        self.cao_cc = p("cao_cat_canh_m", 20.0).value
        self.cao_ht = p("cao_hanh_trinh_m", 25.0).value
        self.cao_tha = p("cao_tha_m", 4.0).value
        self.cho_s = p("cho_sau_tha_s", 3.0).value
        self.toc_do = p("toc_do_m_s", 4.0).value
        self.sai_so = p("sai_so_toi_m", 1.0).value
        self.timeout = p("timeout_s", 600.0).value

        self.geo = None
        self.status = None
        self.batt = None
        self.home = None  # (lat, lon, alt)
        self.state = None
        self.t0 = time.time()
        self.t_state = time.time()
        self.pending = None
        self.ket_qua = None
        self.last_print = 0.0

        self.create_subscription(GeoPoseStamped, "/ap/geopose/filtered", self._on_geo, QOS_AP)
        self.create_subscription(Status, "/ap/status", self._on_status, QOS_AP)
        self.create_subscription(BatteryState, "/ap/battery", lambda m: setattr(self, "batt", m), QOS_AP)
        self.pub_target = self.create_publisher(GlobalPosition, "/ap/cmd_gps_pose", 10)
        self.pub_state = self.create_publisher(String, "/drone_gd1/mission_state", 10)
        self.cli_mode = self.create_client(ModeSwitch, "/ap/mode_switch")
        self.cli_arm = self.create_client(ArmMotors, "/ap/arm_motors")
        self.cli_takeoff = self.create_client(Takeoff, "/ap/experimental/takeoff")
        self.cli_drop = self.create_client(Trigger, "/drone_gd1/drop")
        self._set("CHO_DU_LIEU")
        self.create_timer(0.2, self._step)

    # ------------------------------------------------------------ tien ich
    def _on_geo(self, m):
        self.geo = m

    def _on_status(self, m):
        self.status = m

    def _t(self):
        return time.time() - self.t0

    def _set(self, s, note=""):
        self.state = s
        self.t_state = time.time()
        self.pending = None
        self.get_logger().info(f"TRANG_THAI {s} t={self._t():.1f} {note}".rstrip())
        self.pub_state.publish(String(data=s))

    def _call(self, client, req, on_done):
        """Goi dich vu bat dong bo; khong goi chong khi lan truoc chua xong."""
        if self.pending is not None and not self.pending.done():
            return
        if not client.service_is_ready():
            return
        self.pending = client.call_async(req)
        self.pending.add_done_callback(lambda f: on_done(f.result()))

    def _rel_alt(self):
        return self.geo.pose.position.altitude - self.home[2]

    def _ne(self):
        pos = self.geo.pose.position
        return ne_tu(self.home[0], self.home[1], pos.latitude, pos.longitude)

    def _goto(self, n, e, alt):
        # Chi gui khi dich doi (gui 3 lan vi QoS best effort). Gui lai lien tuc lam WPNav cua ArduPilot
        # tinh lai doan bay tu dau, drone khong tang toc duoc toi WPNAV_SPEED.
        dich = (round(n, 2), round(e, 2), round(float(alt), 2))
        if dich == getattr(self, "_dich_cu", None):
            self._so_lan_gui += 1
            if self._so_lan_gui > 3:
                return
        else:
            self._dich_cu = dich
            self._so_lan_gui = 1
        lat, lon = latlon_tu(self.home[0], self.home[1], n, e)
        msg = GlobalPosition()
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.header.frame_id = "map"
        msg.coordinate_frame = FRAME_GLOBAL_REL_ALT
        msg.type_mask = MASK_CHI_VI_TRI
        msg.latitude = lat
        msg.longitude = lon
        msg.altitude = float(alt)
        self.pub_target.publish(msg)

    def _cach(self, n, e):
        cn, ce = self._ne()
        return math.hypot(cn - n, ce - e)

    def _ket_thuc(self, kq):
        self.ket_qua = kq

    # ------------------------------------------------------------ may trang thai
    def _step(self):
        if self.ket_qua is not None:
            return
        s = self.state
        st = self.status
        if self._t() > self.timeout and s not in ("XONG", "HUY"):
            self._set("HUY", "(qua thoi gian)")
            self._ket_thuc("HUY")
            return
        # Nhuong quyen khi FC khong con o GUIDED trong luc node dang lai
        if s in DANG_LAI and st is not None and st.mode != GUIDED:
            self._set("NHUONG_QUYEN", f"(FC chuyen {TEN_MODE.get(st.mode, st.mode)}, node ngung ra lenh)")
            return

        if s == "CHO_DU_LIEU":
            if self.geo is not None and st is not None:
                self._set("KIEM_TRA")
        elif s == "KIEM_TRA":
            pin = self.batt.percentage * 100 if self.batt is not None else float("nan")
            self.get_logger().info(f"Pin {pin:.0f}%, toc do hanh trinh {self.toc_do} m/s (WPNAV_SPEED), "
                                   f"D cach H {self.d_bac:.0f} m Bac / {self.d_dong:.0f} m Dong")
            if self.batt is not None and pin < 60:
                self._set("HUY", "(pin duoi 60%, khong cat canh)")
                self._ket_thuc("HUY")
                return
            self._set("GUIDED")
        elif s == "GUIDED":
            if st.mode == GUIDED:
                self._set("ARM")
            else:
                req = ModeSwitch.Request()
                req.mode = GUIDED
                self._call(self.cli_mode, req, lambda r: None)
        elif s == "ARM":
            if st.armed:
                pos = self.geo.pose.position
                self.home = (pos.latitude, pos.longitude, pos.altitude)
                self.get_logger().info(f"Diem H: {pos.latitude:.7f}, {pos.longitude:.7f}")
                self._set("CAT_CANH")
            elif time.time() - self.t_state > 1.0:
                req = ArmMotors.Request()
                req.arm = True
                self._call(self.cli_arm, req, lambda r: None)
        elif s == "CAT_CANH":
            if self.pending is None:
                req = Takeoff.Request()
                req.alt = float(self.cao_cc)
                self._call(self.cli_takeoff, req,
                           lambda r: self.get_logger().info(f"Takeoff {self.cao_cc} m: {r.status}"))
            if self._rel_alt() >= self.cao_cc - 0.5:
                self._set("BAY_TOI_D")
        elif s == "BAY_TOI_D":
            self._goto(self.d_bac, self.d_dong, self.cao_ht)
            d = self._cach(self.d_bac, self.d_dong)
            if time.time() - self.last_print > 5:
                self.get_logger().info(f"[BAY_TOI_D] con {d:.0f} m toi D, cao {self._rel_alt():.1f} m")
                self.last_print = time.time()
            if d < self.sai_so and abs(self._rel_alt() - self.cao_ht) < 1.0:
                self._set("HA_XUONG")
        elif s == "HA_XUONG":
            self._goto(self.d_bac, self.d_dong, self.cao_tha)
            if abs(self._rel_alt() - self.cao_tha) < 0.3 and self._cach(self.d_bac, self.d_dong) < 1.5:
                self._set("THA_TAI")
        elif s == "THA_TAI":
            self._goto(self.d_bac, self.d_dong, self.cao_tha)
            if self.pending is None:
                t_goi = time.time()

                def xong(r):
                    kq = "OK" if r.success else "LOI"
                    self.get_logger().info(f"tha tai: servo5={kq} ({time.time() - t_goi:.2f} s) {r.message}")
                    self._set("CHO")
                self._call(self.cli_drop, Trigger.Request(), xong)
            elif time.time() - self.t_state > 10:
                self.get_logger().warn("Dich vu /drone_gd1/drop khong tra loi, bo qua")
                self._set("CHO")
        elif s == "CHO":
            self._goto(self.d_bac, self.d_dong, self.cao_tha)
            if time.time() - self.t_state >= self.cho_s:
                self._set("LEN_LAI")
        elif s == "LEN_LAI":
            self._goto(self.d_bac, self.d_dong, self.cao_ht)
            if self._rel_alt() >= self.cao_ht - 0.5:
                self._set("RTL")
        elif s == "RTL":
            if st.mode == RTL:
                self._set("CHO_HA_CANH")
            else:
                req = ModeSwitch.Request()
                req.mode = RTL
                self._call(self.cli_mode, req, lambda r: None)
        elif s == "CHO_HA_CANH":
            if not st.armed:
                self._set("XONG")
                self._ket_thuc("XONG")
        elif s == "NHUONG_QUYEN":
            if st is not None and not st.armed:
                self._set("HUY", "(drone da ha canh sau khi nhuong quyen)")
                self._ket_thuc("HUY")


def main():
    rclpy.init()
    node = MissionNode()
    try:
        while rclpy.ok() and node.ket_qua is None:
            rclpy.spin_once(node, timeout_sec=0.1)
    except KeyboardInterrupt:
        pass
    kq = node.ket_qua
    node.destroy_node()
    if rclpy.ok():
        rclpy.shutdown()
    sys.exit(0 if kq == "XONG" else 1)


if __name__ == "__main__":
    main()
