"""Bai Lua: kiem thu script Lua (scripts/*.lua) tren SITL truoc khi chep len Pixhawk that.

Muc 7.2 de cuong: tu tha tai o waypoint, tu RTL sau khi tha, canh bao ga treo > 0,6, canh bao pin theo ap co tai.
Mission docs/lua_mission.waypoints KHONG co lenh DO_SET_SERVO: o D chi treo (LOITER_TIME 20 s) o 4 m,
nen viec tha tai va chuyen RTL la do tha_tai.lua lam.
"""
import time

from .common import DOCS_DIR, ROOT, Sim, dat, fmt, md_table, write_md
from .tang1 import doc_waypoints, model_file, phan_tich_mission, tieu_chi_mission, upload_mission, ve_mission

LUA_DIR = ROOT / "scripts"
SCRIPTS = [LUA_DIR / "tha_tai.lua", LUA_DIR / "canh_bao.lua"]
MISSION = DOCS_DIR / "lua_mission.waypoints"


def _co_text(sim, chuoi, t_tu):
    return next((t for t, s in sim.statustext if t >= t_tu and chuoi.lower() in s.lower()), None)


def _cho_text(sim, chuoi, t_tu, timeout):
    sim.wait(lambda: _co_text(sim, chuoi, t_tu) is not None, timeout, f"thong bao '{chuoi}'")
    return _co_text(sim, chuoi, t_tu)


def lua(out, args):
    kq = []   # (ten, do duoc, chuan, ok)
    with Sim(out, "Lua", backend=args.backend, model=args.model or model_file(1.0), track=True,
             scripts=SCRIPTS) as sim:
        # 1. Script nap duoc
        t0 = sim.t_start
        nap = []
        for ten in ("tha_tai.lua", "canh_bao.lua"):
            try:
                _cho_text(sim, f"{ten}: san sang", t0, 60)
                nap.append(True)
            except TimeoutError:
                nap.append(False)
        kq.append(("Script nap tren FC (tha_tai, canh_bao)", " / ".join("co" if x else "khong" for x in nap),
                   "ca hai bao san sang", all(nap)))
        sim.set_param("THA_WP", 4)   # mac dinh 0 (tat); mission lua_mission.waypoints tha o WP4
        tham_so = {p: sim.get_param(p) for p in ("THA_WP", "THA_CHO", "CBAO_GA_MAX", "CBAO_PIN_V")}
        print(f"  Tham so script: {tham_so}", flush=True)

        # 2. Canh bao ga treo: dat tam MOT_THST_HOVER 0,65 khi dang o mat dat
        hv0 = sim.get_param("MOT_THST_HOVER")
        t1 = time.time()
        sim.set_param("MOT_THST_HOVER", 0.65)
        try:
            tg = _cho_text(sim, "ga treo cao", t1, 10) - t1
        except TimeoutError:
            tg = None
        sim.set_param("MOT_THST_HOVER", hv0)
        kq.append(("Canh bao ga treo khi MOT_THST_HOVER = 0,65 (s)", fmt(tg, 1), "<= 5 (nguong 0,6)",
                   tg is not None and tg <= 5))

        # 3. Bay mission khong co lenh tha
        upload_mission(sim, doc_waypoints(MISSION))
        print("  Da nap mission khong co lenh tha, chuyen AUTO va Arm", flush=True)
        sim.set_mode("AUTO")
        sim.arm()
        moc = {"servo": None, "pin": None, "pin_hoi": None}

        def watch(m):
            if m.get_type() == "SERVO_OUTPUT_RAW" and m.servo5_raw >= 1800 and moc["servo"] is None:
                moc["servo"] = time.time()
                print(f"  SERVO5 = {m.servo5_raw} us (do cao {sim.rel_alt():.2f} m)", flush=True)
        sim.listeners.append(watch)
        t_bay = time.time()
        last_print = 0
        while sim.armed() or time.time() - t_bay < 5:
            sim.sleep(0.5)
            # 4. Canh bao pin co tai: khi dang bay di (cach H > 100 m), nang nguong CBAO_PIN_V len tren ap hien tai
            if moc["pin"] is None and moc["servo"] is None and sim.dist_home() > 100 and sim.armed():
                v = sim.last["SYS_STATUS"].voltage_battery / 1000
                moc["pin"] = time.time()
                moc["pin_v"] = v
                print(f"  Dat CBAO_PIN_V = {v + 0.5:.1f} V (ap hien tai {v:.2f} V)", flush=True)
                sim.set_param("CBAO_PIN_V", round(v + 0.5, 1))
            if moc["pin"] is not None and moc["pin_hoi"] is None and time.time() - moc["pin"] > 6:
                sim.set_param("CBAO_PIN_V", tham_so["CBAO_PIN_V"])
                moc["pin_hoi"] = time.time()
            if time.time() - last_print > 10:
                n, e = sim.ne()
                print(f"  t={time.time() - t_bay:5.0f} s  {sim.mode():6s} Bac {n:6.1f} m  Dong {e:5.1f} m  "
                      f"cao {sim.rel_alt():5.1f} m", flush=True)
                last_print = time.time()
            if time.time() - t_bay > 600:
                raise TimeoutError("Mission qua lau")

        t_pin = _co_text(sim, "pin yeu khi co tai", moc["pin"]) if moc["pin"] else None
        tre_pin = None if t_pin is None else t_pin - moc["pin"]
        kq.append(("Canh bao pin co tai khi ap < CBAO_PIN_V (s)", fmt(tre_pin, 1), "<= 3",
                   tre_pin is not None and tre_pin <= 3))
        t_lua_tha = _co_text(sim, "lua: tha tai", t_bay)
        t_rtl = next((t for t, m in sim.mode_changes if t > t_bay and m == "RTL"), None)
        tre_rtl = None if (t_rtl is None or moc["servo"] is None) else t_rtl - moc["servo"]
        kq.append(("Script bao tha tai", "co" if t_lua_tha else "khong", "co", t_lua_tha is not None))
        kq.append(("Tu RTL sau khi tha (s)", fmt(tre_rtl, 1), f"THA_CHO = {tham_so['THA_CHO']:g} +/- 1",
                   tre_rtl is not None and abs(tre_rtl - tham_so["THA_CHO"]) <= 1))

        # 5. Tha tay mac dinh tat (THA_RC = 0). Chi tren SITL: tam dat THA_RC = 9 (kenh trong, khong trung
        # RC5-8 cua FC that) de thu nhanh tha tay, gia lap gat cong tac bang RC override, roi tra ve 0.
        rc_mac_dinh = int(sim.get_param("THA_RC"))
        kq.append(("THA_RC mac dinh (tha tay tat)", str(rc_mac_dinh), "0", rc_mac_dinh == 0))
        ch = 9
        sim.set_param("THA_RC", ch)
        pwm = [0] * 18

        def rc(gia_tri):
            pwm[ch - 1] = gia_tri
            sim.master.mav.rc_channels_override_send(sim.target[0], sim.target[1], *pwm)
        t5 = time.time()
        moc_servo = {"t": None}
        sim.listeners.append(lambda m: m.get_type() == "SERVO_OUTPUT_RAW" and m.servo5_raw >= 1800
                             and time.time() > t5 and moc_servo.update(t=moc_servo["t"] or time.time()))
        for _ in range(10):
            rc(1900)
            sim.sleep(0.3)
        try:
            tr = _cho_text(sim, f"cong tac RC{ch}", t5, 5) - t5
        except TimeoutError:
            tr = None
        rc(1100)
        sim.sleep(1)
        rc(0)
        sim.set_param("THA_RC", 0)
        ok_rc = tr is not None and moc_servo["t"] is not None
        kq.append((f"Tha tay bang cong tac RC{ch} > 1700 us (s)", fmt(tr, 1), "co thong bao va SERVO5 1900", ok_rc))

    r = phan_tich_mission(sim.bin)
    rows_m, n_ok_m, n_m = tieu_chi_mission(r)
    ve_mission(r, out / "Lua_mission.png", "Lua: tha tai va RTL do script tha_tai.lua")
    rows = [[t, v, c, dat(ok)] for t, v, c, ok in kq]
    ok_all = all(ok for *_, ok in kq) and n_ok_m == n_m
    write_md(out / "ket_qua.md", "Lua script tren SITL (muc 7.2)", [
        "Script: `scripts/tha_tai.lua`, `scripts/canh_bao.lua` (chep vao `workdir/scripts`, SCR_ENABLE = 1). "
        "Mission `docs/lua_mission.waypoints` khong co lenh DO_SET_SERVO: o D chi treo 20 s, "
        "nen tha tai va RTL la do script.",
        md_table(["Kiem tra", "Do duoc", "Chuan", "Danh gia"], rows),
        "### 7 tieu chi T1.5 (mission co tha tai bang Lua)",
        md_table(["Tieu chi", "Do duoc", "Chuan", "Danh gia"], rows_m),
        f"**{n_ok_m}/{n_m} tieu chi dat.**", "![Lua](Lua_mission.png)"])
    return ok_all


TESTS = {"lua": lua}
