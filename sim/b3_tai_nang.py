"""B3 lan C: tai toan bo tham so lien tuc qua tram chuyen tiep de WiFi ESP32 truyen nang nhat.

Thay Mission Planner trong lan do C (Mission Planner phai ngat ket noi: tram chi nhan mot client
o cong 5780). CHI DOC: chi gui PARAM_REQUEST_LIST va PARAM_REQUEST_READ, khong gui lenh ghi, lenh arm hay RC nao.

    python -m sim.b3_tai_nang                       # 600 s (10 phut), tcp:127.0.0.1:5780
    python -m sim.b3_tai_nang --thoi-gian 600 --ket-noi tcp:127.0.0.1:5780

Moi luot tai in mot dong (gio theo dong ho may, de ghep voi log tay dieu khien) va ghi CSV
vao logs/b3_tai_nang_<ngay>_<gio>.csv. Ctrl+C de dung som, van in tong ket.
UART TELEM1 115200 baud (8N1) toi da khoang 11 520 byte/s: so byte/s cuoi cung so voi muc nay.
"""
import argparse
import csv
import datetime
import os
import sys
import time

from pymavlink import mavutil

UART_TOI_DA_BS = 115200 / 10  # 8N1: 10 bit moi byte
CHO_YEN_S = 3.0               # khong co PARAM_VALUE trong 3 s thi coi luot tai da dung
XIN_LAI_SAU_S = 1.0           # im 1 s ma con thieu tham so thi xin lai tung cai
SO_LAN_XIN_LAI = 3


def bay_gio():
    return datetime.datetime.now().strftime("%H:%M:%S")


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--ket-noi", default="tcp:127.0.0.1:5780")
    ap.add_argument("--thoi-gian", type=float, default=600.0, help="giay (mac dinh 600 = 10 phut)")
    ap.add_argument("--csv-dir", default="logs")
    ap.add_argument("--thanh-phan", type=int, default=1, help="component id cua FC (mac dinh 1)")
    a = ap.parse_args()

    m = mavutil.mavlink_connection(a.ket_noi, source_system=255, source_component=191)
    print(f"{bay_gio()} Noi {a.ket_noi}, cho HEARTBEAT cua FC (component {a.thanh_phan})...")
    # ESP32 DroneBridge cung gui HEARTBEAT (component 68, ONBOARD_CONTROLLER) va co 18 tham so rieng:
    # phai chon dung FC, neu khong se tai tham so cua ESP (18/18 trong 0,02 s) thay vi cua FC.
    t_cho = time.time()
    hb = None
    while time.time() - t_cho < 15:
        hb = m.recv_match(type="HEARTBEAT", blocking=True, timeout=1)
        if hb is not None and hb.get_srcComponent() == a.thanh_phan and \
                hb.autopilot != mavutil.mavlink.MAV_AUTOPILOT_INVALID:
            break
        hb = None
    if hb is None:
        sys.exit("KHONG CO HEARTBEAT cua FC sau 15 s: tram co chay khong, Mission Planner da ngat chua?")
    fc_sys, fc_comp = hb.get_srcSystem(), hb.get_srcComponent()
    print(f"{bay_gio()} FC sysid {fc_sys} component {fc_comp}. Tai tham so lien tuc {a.thoi_gian:.0f} s (chi doc)")

    os.makedirs(a.csv_dir, exist_ok=True)
    duong_dan = os.path.join(a.csv_dir, f"b3_tai_nang_{datetime.datetime.now():%Y%m%d_%H%M%S}.csv")
    f = open(duong_dan, "w", newline="", encoding="utf-8")
    w = csv.writer(f)
    w.writerow(["luot", "bat_dau_iso", "thoi_gian_s", "so_tham_so", "param_count", "xong", "het_gio",
                "byte_nhan"])

    t_dau = time.time()
    tong_byte = 0
    luot = 0
    so_xong = 0
    try:
        while time.time() - t_dau < a.thoi_gian:
            luot += 1
            t0 = time.time()
            bat_dau = datetime.datetime.now().isoformat(timespec="milliseconds")
            m.mav.param_request_list_send(fc_sys, fc_comp)
            chi_so, dem, byte_luot, t_cuoi = set(), None, 0, time.time()
            xin_lai = 0
            while time.time() - t_dau < a.thoi_gian:
                msg = m.recv_match(blocking=True, timeout=0.5)
                # Nhu Mission Planner: im 1 s ma con thieu thi xin lai tung tham so (PARAM_REQUEST_READ, chi doc)
                if dem and len(chi_so) < dem and time.time() - t_cuoi > XIN_LAI_SAU_S and xin_lai < SO_LAN_XIN_LAI:
                    xin_lai += 1
                    for i in sorted(set(range(dem)) - chi_so)[:50]:
                        m.mav.param_request_read_send(fc_sys, fc_comp, b"", i)
                    t_cuoi = time.time()
                if msg is None:
                    if time.time() - t_cuoi > CHO_YEN_S:
                        break
                    continue
                if msg.get_type() == "BAD_DATA":
                    continue
                byte_luot += len(msg.get_msgbuf())
                if (msg.get_type() == "PARAM_VALUE" and msg.get_srcSystem() == fc_sys
                        and msg.get_srcComponent() == fc_comp):
                    chi_so.add(msg.param_index)
                    dem = msg.param_count
                    t_cuoi = time.time()
                    if dem and len(chi_so) >= dem:
                        break
                elif time.time() - t_cuoi > CHO_YEN_S:
                    break
            dt = time.time() - t0
            xong = bool(dem) and len(chi_so) >= dem
            het_gio = not xong and time.time() - t_dau >= a.thoi_gian
            so_xong += xong
            tong_byte += byte_luot
            w.writerow([luot, bat_dau, f"{dt:.2f}", len(chi_so), dem, int(xong), int(het_gio), byte_luot])
            f.flush()
            print(f"{bay_gio()} luot {luot}: {len(chi_so)}/{dem} tham so trong {dt:.1f} s, "
                  f"{byte_luot / max(dt, 1e-3):.0f} byte/s"
                  f"{'' if xong else ('  (het gio, luot cuoi)' if het_gio else '  (CHUA DU)')}")
    except KeyboardInterrupt:
        print("Dung som (Ctrl+C)")
    finally:
        f.close()
    tong_s = time.time() - t_dau
    bs = tong_byte / max(tong_s, 1e-3)
    print(f"== Tong ket: {luot} luot, {so_xong} luot du tham so, {tong_s:.0f} s, "
          f"{bs:.0f} byte/s ({100 * bs / UART_TOI_DA_BS:.0f} % muc UART 115200; SITL qua TCP co the vuot 100 %)")
    print(f"== CSV: {duong_dan}")


if __name__ == "__main__":
    main()
