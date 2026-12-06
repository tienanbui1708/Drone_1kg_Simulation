"""Tram chuyen tiep MAVLink cho Mission Planner (cong 5780).

Mission Planner noi mot lan vao TCP 127.0.0.1:5780 va de nguyen ket noi. Tram tu noi sang
SITL cua lan bay hien tai (SERIAL1: cong 5762 cho phien Gazebo/ROS 2, 5772 cho bai Tang 1),
tu noi lai khi SITL khoi dong lai, va bo cac ban tin vi tri (0, 0) luc SITL moi bat
(ly do lam ban do Mission Planner nhay ra ngoai khi dang bat Auto Pan).

    python3 -m sim.mp_relay            # chay tien canh (tools/mp_relay.ps1 chay nen)
"""
import os

os.environ.setdefault("MAVLINK20", "1")

import select  # noqa: E402
import socket  # noqa: E402
import time  # noqa: E402

from pymavlink.dialects.v20 import ardupilotmega as mav  # noqa: E402

LISTEN_PORT = int(os.environ.get("MP_RELAY_PORT", "5780"))
UPSTREAMS = [5762, 5772]
VI_TRI = {"GLOBAL_POSITION_INT", "GPS_RAW_INT", "HOME_POSITION", "GPS_GLOBAL_ORIGIN"}


def log(msg):
    print(time.strftime("%H:%M:%S"), msg, flush=True)


def la_vi_tri_0(m):
    t = m.get_type()
    if t not in VI_TRI:
        return False
    lat = getattr(m, "lat", getattr(m, "latitude", 1))
    lon = getattr(m, "lon", getattr(m, "longitude", 1))
    return lat == 0 and lon == 0


def connect_upstream():
    for port in UPSTREAMS:
        s = socket.socket()
        s.settimeout(0.5)
        try:
            s.connect(("127.0.0.1", port))
            s.settimeout(None)
            log(f"Da noi SITL cong {port}")
            return s, port
        except OSError:
            s.close()
    return None, None


def main():
    srv = socket.socket()
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(("0.0.0.0", LISTEN_PORT))
    srv.listen(1)
    log(f"Tram chuyen tiep dang nghe cong {LISTEN_PORT}")
    client = None
    up, up_port = None, None
    parser = mav.MAVLink(None)
    parser.robust_parsing = True
    dropped = 0
    last_try = 0
    while True:
        if up is None and time.time() - last_try > 0.5:
            last_try = time.time()
            up, up_port = connect_upstream()
            parser = mav.MAVLink(None)
            parser.robust_parsing = True
        socks = [srv] + [s for s in (client, up) if s is not None]
        r, _, _ = select.select(socks, [], [], 0.5)
        for s in r:
            if s is srv:
                c, addr = srv.accept()
                if client is not None:
                    client.close()
                client = c
                log(f"Mission Planner da noi tu {addr}")
            elif s is client:
                data = client.recv(4096)
                if not data:
                    log("Mission Planner ngat ket noi")
                    client.close()
                    client = None
                elif up is not None:
                    try:
                        up.sendall(data)
                    except OSError:
                        up.close()
                        up = None
            elif s is up:
                try:
                    data = up.recv(4096)
                except OSError:
                    data = b""
                if not data:
                    log(f"SITL cong {up_port} da tat, cho SITL moi...")
                    up.close()
                    up = None
                    continue
                msgs = parser.parse_buffer(data) or []
                out = bytearray()
                for m in msgs:
                    if la_vi_tri_0(m):
                        dropped += 1
                        if dropped % 50 == 1:
                            log(f"Bo ban tin vi tri (0, 0): {dropped}")
                        continue
                    out += m.get_msgbuf()
                if client is not None and out:
                    try:
                        client.sendall(bytes(out))
                    except OSError:
                        client.close()
                        client = None


if __name__ == "__main__":
    main()
