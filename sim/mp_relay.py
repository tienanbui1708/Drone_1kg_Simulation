"""Tram chuyen tiep MAVLink cho Mission Planner (cong 5780).

Mission Planner noi mot lan vao TCP 127.0.0.1:5780 va de nguyen ket noi. Tram tu noi sang
SITL cua lan bay hien tai (SERIAL1: cong 5762 cho phien Gazebo/ROS 2, 5772 cho bai Tang 1),
tu noi lai khi SITL khoi dong lai, va bo cac ban tin vi tri (0, 0) luc SITL moi bat
(ly do lam ban do Mission Planner nhay ra ngoai khi dang bat Auto Pan).

Them tu 14/12/2026:
  --nguon udp:HOST:PORT  Nguon la drone that qua cau WiFi ESP32 (UDP) thay cho SITL (TCP).
                         Tram nghe UDP, nho dia chi ESP tu goi dau tien, goi cua Mission Planner
                         gui nguoc ve dia chi do.
  --nhanh HOST:PORT      Nhanh phu, chi gui mot chieu (drone -> nhanh), vi du node ROS 2
                         giam_sat_mavlink trong WSL. Tram khong doc gi tu nhanh, nen nhanh
                         khong gui duoc lenh len FC. Nhanh nhan du lieu goc (khong loc vi tri
                         (0, 0)) de node dem dung ti le mat goi. Dung duoc nhieu lan.

    python3 -m sim.mp_relay                                   # SITL, nhu cu (tools/mp_relay.ps1 chay nen)
    python3 -m sim.mp_relay --nhanh 127.0.0.1:14551           # SITL + nhanh cho node ROS 2 (cung WSL)
    python -m sim.mp_relay --nguon udp:0.0.0.0:14550 --nhanh <IP WSL>:14551
                                                              # drone that, chay tren Windows
                                                              # (tools/mp_relay_drone.ps1)
"""
import argparse
import os

os.environ.setdefault("MAVLINK20", "1")

import select  # noqa: E402
import socket  # noqa: E402
import time  # noqa: E402

from pymavlink.dialects.v20 import ardupilotmega as mav  # noqa: E402

LISTEN_PORT = int(os.environ.get("MP_RELAY_PORT", "5780"))
UPSTREAMS = [5762, 5772]
VI_TRI = {"GLOBAL_POSITION_INT", "GPS_RAW_INT", "HOME_POSITION", "GPS_GLOBAL_ORIGIN"}
MAT_NGUON_S = 3.0  # che do UDP: khong co du lieu tu drone qua thoi gian nay thi bao


def log(msg):
    print(time.strftime("%H:%M:%S"), msg, flush=True)


def la_vi_tri_0(m):
    t = m.get_type()
    if t not in VI_TRI:
        return False
    lat = getattr(m, "lat", getattr(m, "latitude", 1))
    lon = getattr(m, "lon", getattr(m, "longitude", 1))
    return lat == 0 and lon == 0


def tach_dia_chi(chuoi, ten):
    """'HOST:PORT' -> (host, port). Sai dinh dang thi dung chuong trinh."""
    host, _, port = chuoi.rpartition(":")
    if not host or not port.isdigit():
        raise SystemExit(f"{ten} phai co dang HOST:PORT, nhan duoc '{chuoi}'")
    return host, int(port)


def doc_tham_so():
    p = argparse.ArgumentParser(description="Tram chuyen tiep MAVLink cho Mission Planner")
    p.add_argument("--nguon", default="",
                   help="udp:HOST:PORT de nhan tu drone that (cau WiFi ESP32). Bo trong = SITL (TCP)")
    p.add_argument("--nhanh", action="append", default=[], metavar="HOST:PORT",
                   help="nhanh UDP chi gui mot chieu (vi du node ROS 2 trong WSL); dung nhieu lan duoc")
    a = p.parse_args()
    nguon = None
    if a.nguon:
        if not a.nguon.startswith("udp:"):
            raise SystemExit("--nguon chi ho tro udp:HOST:PORT")
        nguon = tach_dia_chi(a.nguon[4:], "--nguon")
    nhanh = [tach_dia_chi(x, "--nhanh") for x in a.nhanh]
    return nguon, nhanh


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


def mo_nguon_udp(dia_chi):
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
        # Windows: SO_REUSEADDR cho chuong trinh khac nghe chung cong -> goi drone bi chia doi.
        # Giu cong mot minh.
        s.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
    else:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    if hasattr(socket, "SIO_UDP_CONNRESET"):
        # Windows: khong de goi ICMP "port unreachable" lam recvfrom bao loi
        s.ioctl(socket.SIO_UDP_CONNRESET, False)
    try:
        s.bind(dia_chi)
    except OSError as e:
        s.close()
        raise SystemExit(
            f"KHONG MO DUOC UDP {dia_chi[0]}:{dia_chi[1]} ({e}).\n"
            "Cong dang bi chuong trinh khac giu, thuong la Mission Planner (tu nghe UDP 14550).\n"
            "Tat Mission Planner, chay tram truoc, roi mo lai Mission Planner va Connect TCP 127.0.0.1 cong 5780.")
    log(f"Nghe drone that qua UDP {dia_chi[0]}:{dia_chi[1]}")
    return s


class NhanhPhu:
    """Gui ban sao du lieu drone -> mat dat toi cac dia chi UDP. Khong bao gio doc tu socket nay."""

    def __init__(self, dia_chi):
        self.dia_chi = dia_chi
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM) if dia_chi else None
        self.loi = 0
        for host, port in dia_chi:
            log(f"Nhanh phu (chi gui): {host}:{port}")

    def gui(self, data):
        for d in self.dia_chi:
            try:
                self.sock.sendto(data, d)
            except OSError as e:
                # Vi du WSL chua bat hoac doi IP: bao thua, khong dung tram
                self.loi += 1
                if self.loi % 100 == 1:
                    log(f"Loi gui nhanh {d[0]}:{d[1]} ({e}); lan thu {self.loi}")


def main():
    nguon, nhanh_dia_chi = doc_tham_so()
    nhanh = NhanhPhu(nhanh_dia_chi)

    srv = socket.socket()
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(("0.0.0.0", LISTEN_PORT))
    srv.listen(1)
    log(f"Tram chuyen tiep dang nghe cong {LISTEN_PORT}")
    client = None
    parser = mav.MAVLink(None)
    parser.robust_parsing = True
    dropped = 0
    last_try = 0

    # Nguon: SITL (TCP, tu noi lai) hoac drone that (UDP, socket co dinh)
    udp_mode = nguon is not None
    up, up_port = (mo_nguon_udp(nguon), nguon[1]) if udp_mode else (None, None)
    up_peer = None           # dia chi ESP, hoc tu goi dau tien (che do UDP)
    t_nhan_cuoi = None
    da_bao_mat = False

    while True:
        if not udp_mode and up is None and time.time() - last_try > 0.5:
            last_try = time.time()
            up, up_port = connect_upstream()
            parser = mav.MAVLink(None)
            parser.robust_parsing = True
        if udp_mode and t_nhan_cuoi and not da_bao_mat and time.time() - t_nhan_cuoi > MAT_NGUON_S:
            log(f"Mat du lieu tu drone {MAT_NGUON_S:.0f} s (WiFi?)")
            da_bao_mat = True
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
                try:
                    data = client.recv(4096)
                except OSError:  # Mission Planner dong kieu reset (hay gap tren Windows)
                    data = b""
                if not data:
                    log("Mission Planner ngat ket noi")
                    client.close()
                    client = None
                elif udp_mode:
                    if up_peer is not None:
                        try:
                            up.sendto(data, up_peer)
                        except OSError:
                            pass
                elif up is not None:
                    try:
                        up.sendall(data)
                    except OSError:
                        up.close()
                        up = None
            elif s is up:
                if udp_mode:
                    try:
                        data, peer = up.recvfrom(65535)
                    except OSError:
                        continue  # Windows: ICMP port unreachable lam recvfrom bao loi, bo qua
                    if peer != up_peer:
                        log(f"Nhan du lieu drone tu {peer[0]}:{peer[1]}")
                        up_peer = peer
                    t_nhan_cuoi = time.time()
                    if da_bao_mat:
                        log("Du lieu drone da co lai")
                        da_bao_mat = False
                else:
                    try:
                        data = up.recv(4096)
                    except OSError:
                        data = b""
                    if not data:
                        log(f"SITL cong {up_port} da tat, cho SITL moi...")
                        up.close()
                        up = None
                        continue
                # Nhanh nhan du lieu goc, chua loc: bo goi (0, 0) se lam node dem sai ti le mat goi
                nhanh.gui(data)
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
