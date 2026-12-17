"""Node ROS 2 giám sát drone thật qua MAVLink (cầu WiFi ESP32 hoặc USB).

Chỉ đọc: node không gửi bất kỳ gói MAVLink nào lên FC (AGENTS.md, quy tắc 5).
Tốc độ luồng telemetry do Mission Planner yêu cầu qua mp_relay.py; node chỉ nghe.

Firmware tham chiếu: ArduCopter V4.7.2 (fb773567).

Chạy (WSL Ubuntu 24.04, ROS 2 Jazzy):
  ros2 run drone_gd1 giam_sat_mavlink --ros-args \
      -p ket_noi:=udpin:0.0.0.0:14551 -p csv_dir:=$HOME/logs

Topic phát ra:
  /drone/gps          sensor_msgs/NavSatFix   (GLOBAL_POSITION_INT, GPS_RAW_INT)
  /drone/do_cao_tuong_doi std_msgs/Float32    (GLOBAL_POSITION_INT.relative_alt, m)
  /drone/van_toc      geometry_msgs/Vector3   (GLOBAL_POSITION_INT vx, vy, vz, m/s, NED)
  /drone/pin          sensor_msgs/BatteryState (SYS_STATUS)
  /drone/che_do       std_msgs/String         (HEARTBEAT)
  /drone/da_arm       std_msgs/Bool           (HEARTBEAT)
  /drone/statustext   std_msgs/String         (STATUSTEXT)
  /drone/lien_ket     diagnostic_msgs/DiagnosticStatus (tuổi heartbeat, mất gói)
"""

import csv
import math
import os
import time
from datetime import datetime

import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from pymavlink import mavutil

from diagnostic_msgs.msg import DiagnosticStatus, KeyValue
from geometry_msgs.msg import Vector3
from sensor_msgs.msg import BatteryState, NavSatFix, NavSatStatus
from std_msgs.msg import Bool, Float32, String

CSV_COT = [
    'thoi_gian_iso', 'thoi_gian_unix', 'che_do', 'da_arm',
    'lat', 'lon', 'do_cao_msl_m', 'do_cao_tuong_doi_m',
    'vx_m_s', 'vy_m_s', 'vz_m_s',
    'ap_pin_v', 'dong_pin_a', 'pin_con_pt',
    'gps_fix', 'so_ve_tinh',
    'tuoi_heartbeat_s', 'goi_nhan', 'goi_mat', 'ti_le_mat_pt',
]


class GiamSatMavlink(Node):
    def __init__(self):
        super().__init__('giam_sat_mavlink')

        self.declare_parameter('ket_noi', 'udpin:0.0.0.0:14551')
        self.declare_parameter('baud', 115200)          # chỉ dùng khi ket_noi là cổng COM / tty
        self.declare_parameter('sysid', 1)              # SYSID_THISMAV của FC
        self.declare_parameter('timeout_heartbeat_s', 10.0)
        self.declare_parameter('mat_lien_ket_s', 3.0)
        self.declare_parameter('csv_dir', 'logs')
        self.declare_parameter('chu_ky_csv_s', 0.2)

        ket_noi = self.get_parameter('ket_noi').value
        baud = int(self.get_parameter('baud').value)
        self.sysid = int(self.get_parameter('sysid').value)
        self.mat_lien_ket_s = float(self.get_parameter('mat_lien_ket_s').value)

        self.get_logger().info(f'Kết nối {ket_noi} (chỉ đọc)')
        self.mav = mavutil.mavlink_connection(ket_noi, baud=baud, autoreconnect=True)

        timeout = float(self.get_parameter('timeout_heartbeat_s').value)
        hb = self.mav.wait_heartbeat(timeout=timeout)
        if hb is None:
            self.get_logger().warn(
                f'Không có heartbeat sau {timeout:.0f} s. Vẫn tiếp tục nghe.')
        else:
            self.get_logger().info(
                f'Heartbeat từ sysid {hb.get_srcSystem()}, comp {hb.get_srcComponent()}')

        # Publisher
        self.pub_gps = self.create_publisher(NavSatFix, 'drone/gps', 10)
        self.pub_alt = self.create_publisher(Float32, 'drone/do_cao_tuong_doi', 10)
        self.pub_vel = self.create_publisher(Vector3, 'drone/van_toc', 10)
        self.pub_pin = self.create_publisher(BatteryState, 'drone/pin', 10)
        self.pub_mode = self.create_publisher(String, 'drone/che_do', 10)
        self.pub_arm = self.create_publisher(Bool, 'drone/da_arm', 10)
        self.pub_text = self.create_publisher(String, 'drone/statustext', 50)
        self.pub_link = self.create_publisher(DiagnosticStatus, 'drone/lien_ket', 10)

        # Trạng thái
        self.s = {k: float('nan') for k in CSV_COT}
        self.s['che_do'] = ''
        self.s['da_arm'] = ''
        self.t_heartbeat = None
        self.seq_cuoi = None
        self.goi_nhan = 0
        self.goi_mat = 0
        self.da_bao_mat = False

        # CSV có timestamp
        csv_dir = self.get_parameter('csv_dir').value
        os.makedirs(csv_dir, exist_ok=True)
        ten = datetime.now().strftime('ros2_giam_sat_%Y%m%d_%H%M%S.csv')
        self.csv_path = os.path.join(csv_dir, ten)
        self.csv_file = open(self.csv_path, 'w', newline='', encoding='utf-8')
        self.csv = csv.DictWriter(self.csv_file, fieldnames=CSV_COT)
        self.csv.writeheader()
        self.get_logger().info(f'Ghi CSV: {self.csv_path}')

        self.create_timer(0.01, self.doc_mavlink)
        self.create_timer(float(self.get_parameter('chu_ky_csv_s').value), self.ghi_csv)
        self.create_timer(1.0, self.kiem_tra_lien_ket)

    # ------------------------------------------------------------------
    def doc_mavlink(self):
        # Đọc hết gói đang chờ, không chặn vòng lặp ROS.
        for _ in range(200):
            msg = self.mav.recv_match(blocking=False)
            if msg is None:
                return
            if msg.get_type() == 'BAD_DATA':
                continue
            if msg.get_srcSystem() != self.sysid:
                continue
            if msg.get_srcComponent() == mavutil.mavlink.MAV_COMP_ID_AUTOPILOT1:
                self.dem_mat_goi(msg.get_seq())
            xu_ly = getattr(self, f'xu_ly_{msg.get_type()}', None)
            if xu_ly is not None:
                xu_ly(msg)

    def dem_mat_goi(self, seq):
        # Số thứ tự MAVLink quay vòng 0..255; khoảng trống = gói mất (phép đo M2).
        self.goi_nhan += 1
        if self.seq_cuoi is not None:
            khoang = (seq - self.seq_cuoi - 1) % 256
            if khoang < 128:          # bỏ qua gói lặp hoặc đảo thứ tự
                self.goi_mat += khoang
        self.seq_cuoi = seq

    # ------------------------------------------------------------------
    def xu_ly_HEARTBEAT(self, m):
        if m.get_srcComponent() != mavutil.mavlink.MAV_COMP_ID_AUTOPILOT1:
            return
        if m.autopilot == mavutil.mavlink.MAV_AUTOPILOT_INVALID:
            return
        self.t_heartbeat = time.monotonic()
        if self.da_bao_mat:
            self.get_logger().info('Liên kết MAVLink đã có lại')
            self.da_bao_mat = False
        che_do = mavutil.mode_string_v10(m)
        da_arm = bool(m.base_mode & mavutil.mavlink.MAV_MODE_FLAG_SAFETY_ARMED)
        if che_do != self.s['che_do']:
            self.get_logger().info(f'Chế độ: {che_do}')
        self.s['che_do'] = che_do
        self.s['da_arm'] = int(da_arm)
        self.pub_mode.publish(String(data=che_do))
        self.pub_arm.publish(Bool(data=da_arm))

    def xu_ly_GLOBAL_POSITION_INT(self, m):
        self.s['lat'] = m.lat / 1e7
        self.s['lon'] = m.lon / 1e7
        self.s['do_cao_msl_m'] = m.alt / 1000.0
        self.s['do_cao_tuong_doi_m'] = m.relative_alt / 1000.0
        self.s['vx_m_s'] = m.vx / 100.0
        self.s['vy_m_s'] = m.vy / 100.0
        self.s['vz_m_s'] = m.vz / 100.0

        fix = NavSatFix()
        fix.header.stamp = self.get_clock().now().to_msg()
        fix.header.frame_id = 'wgs84'
        fix.latitude = self.s['lat']
        fix.longitude = self.s['lon']
        fix.altitude = self.s['do_cao_msl_m']
        co_fix = not math.isnan(self.s['gps_fix']) and self.s['gps_fix'] >= 3
        fix.status.status = NavSatStatus.STATUS_FIX if co_fix else NavSatStatus.STATUS_NO_FIX
        fix.status.service = NavSatStatus.SERVICE_GPS
        fix.position_covariance_type = NavSatFix.COVARIANCE_TYPE_UNKNOWN
        self.pub_gps.publish(fix)
        self.pub_alt.publish(Float32(data=float(self.s['do_cao_tuong_doi_m'])))
        self.pub_vel.publish(Vector3(x=self.s['vx_m_s'], y=self.s['vy_m_s'], z=self.s['vz_m_s']))

    def xu_ly_GPS_RAW_INT(self, m):
        self.s['gps_fix'] = m.fix_type
        self.s['so_ve_tinh'] = m.satellites_visible

    def xu_ly_SYS_STATUS(self, m):
        self.s['ap_pin_v'] = m.voltage_battery / 1000.0
        self.s['dong_pin_a'] = m.current_battery / 100.0 if m.current_battery >= 0 else float('nan')
        self.s['pin_con_pt'] = m.battery_remaining if m.battery_remaining >= 0 else float('nan')

        b = BatteryState()
        b.header.stamp = self.get_clock().now().to_msg()
        b.voltage = float(self.s['ap_pin_v'])
        b.current = -float(self.s['dong_pin_a'])   # quy ước ROS: xả là âm
        b.percentage = (float(self.s['pin_con_pt']) / 100.0
                        if not math.isnan(self.s['pin_con_pt']) else float('nan'))
        b.power_supply_technology = BatteryState.POWER_SUPPLY_TECHNOLOGY_LIPO
        b.present = True
        self.pub_pin.publish(b)

    def xu_ly_STATUSTEXT(self, m):
        text = m.text if isinstance(m.text, str) else m.text.decode(errors='replace')
        text = text.rstrip('\x00')
        self.get_logger().info(f'FC [{m.severity}]: {text}')
        self.pub_text.publish(String(data=f'[{m.severity}] {text}'))

    # ------------------------------------------------------------------
    def tuoi_heartbeat(self):
        if self.t_heartbeat is None:
            return float('inf')
        return time.monotonic() - self.t_heartbeat

    def ti_le_mat(self):
        tong = self.goi_nhan + self.goi_mat
        return 100.0 * self.goi_mat / tong if tong else 0.0

    def kiem_tra_lien_ket(self):
        tuoi = self.tuoi_heartbeat()
        if tuoi > self.mat_lien_ket_s and not self.da_bao_mat:
            if self.t_heartbeat is None:
                self.get_logger().warn('Chưa nhận heartbeat nào từ FC (relay, WiFi?)')
            else:
                self.get_logger().warn(f'Mất heartbeat {tuoi:.1f} s (WiFi?)')
            self.da_bao_mat = True

        d = DiagnosticStatus()
        d.name = 'mavlink_wifi'
        d.hardware_id = f'sysid_{self.sysid}'
        mat = tuoi > self.mat_lien_ket_s
        # level là kiểu bytes trong rclpy: b'\x00' vẫn "đúng" khi xét if, nên dùng biến mat
        d.level = DiagnosticStatus.ERROR if mat else DiagnosticStatus.OK
        d.message = 'mất liên kết' if mat else 'ổn'
        d.values = [
            KeyValue(key='tuoi_heartbeat_s', value=f'{tuoi:.2f}'),
            KeyValue(key='goi_nhan', value=str(self.goi_nhan)),
            KeyValue(key='goi_mat', value=str(self.goi_mat)),
            KeyValue(key='ti_le_mat_pt', value=f'{self.ti_le_mat():.2f}'),
        ]
        self.pub_link.publish(d)

    def ghi_csv(self):
        now = time.time()
        hang = dict(self.s)
        hang['thoi_gian_iso'] = datetime.fromtimestamp(now).isoformat(timespec='milliseconds')
        hang['thoi_gian_unix'] = f'{now:.3f}'
        hang['tuoi_heartbeat_s'] = f'{self.tuoi_heartbeat():.2f}'
        hang['goi_nhan'] = self.goi_nhan
        hang['goi_mat'] = self.goi_mat
        hang['ti_le_mat_pt'] = f'{self.ti_le_mat():.2f}'
        self.csv.writerow(hang)
        self.csv_file.flush()

    def destroy_node(self):
        self.csv_file.close()
        self.mav.close()
        super().destroy_node()


def main(args=None):
    rclpy.init(args=args)
    node = GiamSatMavlink()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
