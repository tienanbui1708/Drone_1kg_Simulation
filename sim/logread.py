"""Doc log DataFlash (.BIN) cua ArduPilot va cac ham thong ke nho."""
import math
import statistics

from pymavlink import mavutil


def load(path, types):
    """Tra ve dict: ten ban tin -> danh sach dict (them khoa 't' = giay tu luc FC khoi dong)."""
    types = list(types)
    out = {t: [] for t in types}
    log = mavutil.mavlink_connection(str(path))
    while True:
        m = log.recv_match(type=types)
        if m is None:
            break
        d = m.to_dict()
        d["t"] = getattr(m, "TimeUS", 0) * 1e-6
        out[m.get_type()].append(d)
    return out


def window(rows, t0, t1):
    return [r for r in rows if t0 <= r["t"] <= t1]


def col(rows, key):
    return [r[key] for r in rows if key in r]


def mean(xs):
    xs = list(xs)
    return statistics.fmean(xs) if xs else float("nan")


def std(xs):
    xs = list(xs)
    return statistics.pstdev(xs) if len(xs) > 1 else float("nan")


def last(rows, key, default=float("nan")):
    return rows[-1][key] if rows else default


def at(rows, t, key):
    """Gia tri gan thoi diem t nhat."""
    if not rows:
        return float("nan")
    best = min(rows, key=lambda r: abs(r["t"] - t))
    return best[key]


def motor_pwm(rcou_rows):
    """Trung binh PWM tung dong co M1..M4 trong cua so."""
    return [mean(col(rcou_rows, f"C{i}")) for i in range(1, 5)]


def mode_times(mode_rows):
    """[(t, ten_che_do)] tu ban tin MODE."""
    from .common import MODE_NAME
    out = []
    for r in mode_rows:
        name = MODE_NAME.get(r.get("ModeNum", r.get("Mode")), str(r.get("Mode")))
        out.append((r["t"], name))
    return out


def tilt_deg(roll, pitch):
    return math.degrees(math.acos(max(-1.0, min(1.0, math.cos(math.radians(roll)) * math.cos(math.radians(pitch))))))
