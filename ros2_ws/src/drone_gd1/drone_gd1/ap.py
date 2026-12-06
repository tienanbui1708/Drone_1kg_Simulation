"""Giao dien voi ArduPilot qua DDS (/ap/...) dung chung cho cac node."""
import math

from rclpy.qos import QoSDurabilityPolicy, QoSHistoryPolicy, QoSProfile, QoSReliabilityPolicy

# Che do bay ArduCopter
GUIDED, AUTO, RTL, LAND = 4, 3, 6, 9
TEN_MODE = {0: "STABILIZE", 2: "ALT_HOLD", 3: "AUTO", 4: "GUIDED", 5: "LOITER", 6: "RTL", 9: "LAND",
            16: "POSHOLD", 17: "BRAKE", 21: "SMART_RTL"}

# Topic ArduPilot phat theo kieu best effort
QOS_AP = QoSProfile(reliability=QoSReliabilityPolicy.BEST_EFFORT, durability=QoSDurabilityPolicy.VOLATILE,
                    history=QoSHistoryPolicy.KEEP_LAST, depth=1)

R_EARTH = 6378137.0


def ne_tu(lat0, lon0, lat, lon):
    """(Bac, Dong) tinh bang m tu diem (lat0, lon0)."""
    n = math.radians(lat - lat0) * R_EARTH
    e = math.radians(lon - lon0) * R_EARTH * math.cos(math.radians(lat0))
    return n, e


def latlon_tu(lat0, lon0, n, e):
    return (lat0 + math.degrees(n / R_EARTH),
            lon0 + math.degrees(e / (R_EARTH * math.cos(math.radians(lat0)))))


# ------------------------------------------------------------ trang thai Arm / che do
# /ap/status (ardupilot_msgs/Status) chi co tu ArduPilot 4.7. Ban 4.6.3 dang ghim cho ca 3 tang chua co,
# nen ap_status_node doc HEARTBEAT MAVLink va phat lai len STATUS_DU_PHONG. Node dang ky ca hai nguon.
STATUS_DU_PHONG = "/drone_gd1/ap_status"


def dang_ky_status(node, cb):
    """Goi cb(m) voi m.mode (so che do ArduCopter) va m.armed (bool) moi khi co trang thai moi."""
    from types import SimpleNamespace

    from std_msgs.msg import UInt8MultiArray
    try:
        from ardupilot_msgs.msg import Status
        node.create_subscription(Status, "/ap/status", cb, QOS_AP)
    except ImportError:
        pass
    node.create_subscription(
        UInt8MultiArray, STATUS_DU_PHONG,
        lambda m: cb(SimpleNamespace(mode=int(m.data[0]), armed=bool(m.data[1]))), 10)
