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
