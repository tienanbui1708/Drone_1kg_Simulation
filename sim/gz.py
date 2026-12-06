"""Lenh nho cho Gazebo Harmonic (goi qua CLI 'gz')."""
import random
import subprocess
import threading

WORLD_NAME = "tarot_world"
DETACH_TOPIC = "/tarot650/payload/detach"


def gz_pub(topic, msg_type, payload):
    r = subprocess.run(["gz", "topic", "-t", topic, "-m", msg_type, "-p", payload],
                       capture_output=True, text=True, timeout=10)
    return r.returncode == 0


def detach_payload():
    """Thao khop DetachableJoint: khoi tai roi khoi drone."""
    return gz_pub(DETACH_TOPIC, "gz.msgs.Empty", "")


def set_wind(speed_from_north, world=WORLD_NAME):
    """Gio thoi tu huong Bac (toc do m/s). Gazebo: x Dong, y Bac, z len."""
    # Luon bat WindEffects (ke ca gio 0): plugin tinh luc theo van toc gio tru van toc link, nen khi lang gio
    # drone bay van chiu luc can. Tat di thi Gazebo khong con luc can than (bay 4 m/s nghieng 0 do).
    enable = "true"
    return gz_pub(f"/world/{world}/wind", "gz.msgs.Wind",
                  f"linear_velocity: {{x: 0, y: {-speed_from_north:.2f}, z: 0}}, enable_wind: {enable}")


class GioGiat:
    """Gio co giat: doi toc do moi 0,5 s quanh gia tri trung binh."""

    def __init__(self, mean, gust, world=WORLD_NAME):
        self.mean, self.gust, self.world = mean, gust, world
        self._stop = threading.Event()
        self._t = threading.Thread(target=self._run, daemon=True)

    def _run(self):
        while not self._stop.is_set():
            set_wind(max(0.0, self.mean + random.gauss(0, self.gust)), self.world)
            self._stop.wait(0.5)

    def start(self):
        self._t.start()

    def stop(self):
        self._stop.set()
        self._t.join(timeout=2)
        set_wind(0, self.world)
