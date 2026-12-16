"""Cac bai Tang 1 (T1.1 - T1.8). Moi bai cung chay duoc tren vat ly Gazebo (backend='gz')
cho cac bai kiem cheo cua Tang 2 (T1.2, T1.3, T1.4, T1.7) va T2.3 (mission).
"""
import math
import time

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from . import gz, logread as L  # noqa: E402
from .common import (D_NORTH, DOCS_DIR, HOME_LAT, HOME_LON, MODELS_DIR, Sim, bay_len,  # noqa: E402
                     dat, fmt, md_table, ne_from_latlon, thrust_frac_vatly, write_md)

TAI_KG = [0.0, 0.25, 0.5, 0.75, 1.0]
M_KHONG_TAI = 2.9
T_MAX_25V_KG = 3.29


def model_file(tai):
    return f"tarot650_{M_KHONG_TAI + tai:g}kg.json"


def chuan_hover(tai):
    """Ga treo ly thuyet = m / (4 * Tmax o pin day)."""
    return (M_KHONG_TAI + tai) / (4 * T_MAX_25V_KG)


# =========================================================== T1.1 Treo
def bay_treo(sim, alt=10, hold=40):
    bay_len(sim, alt)
    sim.goto(0, 0, alt)
    sim.sleep(5)
    t0 = sim.boot_s()
    end = time.time() + hold
    while time.time() < end:
        sim.goto(0, 0, alt)
        sim.sleep(2)
    t1 = sim.boot_s()
    sim.land_wait()
    return t0, t1


def phan_tich_treo(bin_path, t0, t1):
    d = L.load(bin_path, ["CTUN", "RCOU", "BAT"])
    w0, w1 = t0 + 10, t1  # bo 10 s dau de ArduPilot hoc xong ga treo
    ctun = L.window(d["CTUN"], w0, w1)
    rcou = L.window(d["RCOU"], w0, w1)
    bat = L.window(d["BAT"], w0, w1)
    pwm = L.motor_pwm(rcou)
    volt = L.mean(L.col(bat, "Volt"))
    curr = L.mean(L.col(bat, "Curr"))
    return {
        "thh": L.last(ctun, "ThH"),
        "tho": L.mean(L.col(ctun, "ThO")),
        "pwm": pwm,
        "pwm_tb": L.mean(pwm),
        "volt": volt,
        "curr": curr,
        "power": volt * curr if bat else float("nan"),
        "alt_std": L.std(L.col(ctun, "Alt")),
        "series": d,
    }


def ve_treo(r, t0, t1, path, title):
    d = r["series"]
    fig, ax = plt.subplots(3, 1, figsize=(9, 8), sharex=True)
    c = d["CTUN"]
    ax[0].plot(L.col(c, "t"), L.col(c, "Alt"), label="Do cao (m)")
    ax[0].plot(L.col(c, "t"), L.col(c, "DAlt"), "--", label="Do cao dat")
    ax[0].set_ylabel("m")
    ax[0].legend()
    for i in range(1, 5):
        ax[1].plot(L.col(d["RCOU"], "t"), L.col(d["RCOU"], f"C{i}"), label=f"M{i}")
    ax[1].set_ylabel("PWM (us)")
    ax[1].set_ylim(1000, 2000)
    ax[1].legend(ncol=4)
    if d["BAT"]:
        ax[2].plot(L.col(d["BAT"], "t"), L.col(d["BAT"], "Curr"), color="tab:red")
        ax[2].set_ylabel("Dong (A)")
    else:
        ax[2].plot(L.col(c, "t"), L.col(c, "ThO"), color="tab:red")
        ax[2].set_ylabel("Ga (ThO)")
    for a in ax:
        a.axvspan(t0 + 10, t1, color="0.9")
        a.grid(alpha=0.3)
    ax[2].set_xlabel("Thoi gian tu luc FC khoi dong (s)")
    fig.suptitle(title)
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)


def t11(out, args):
    model = args.model or model_file(1.0)
    with Sim(out, "T1.1", backend=args.backend, model=model, live=args.live,
             world=args.world_for(1.0) if args.backend == "gz" else None, gui=args.gui) as sim:
        t0, t1 = bay_treo(sim)
    if sim.bin is None:
        raise RuntimeError("Khong co log .BIN (che do live khong lay duoc log)")
    r = phan_tich_treo(sim.bin, t0, t1)
    mass = _mass(model)
    chuan = mass / (4 * T_MAX_25V_KG)
    ve_treo(r, t0, t1, out / "T1.1_treo.png", f"T1.1 Treo 10 m - {model}")
    rows = [
        ["MOT_THST_HOVER (hoc duoc)", fmt(r["thh"], 3), f"~{chuan:.3f} (m/(4*3,29 kg))",
         dat(abs(r["thh"] - chuan) < 0.02)],
        ["Ga trung binh ThO", fmt(r["tho"], 3), "-", ""],
        ["PWM trung binh 4 motor (us)", fmt(r["pwm_tb"], 0), "~1528 (1 kg), ~1462 (0 kg)", ""],
        ["PWM M1/M2/M3/M4 (us)", " / ".join(fmt(p, 0) for p in r["pwm"]), "gan bang nhau", ""],
        ["Dien ap / dong khi treo", f"{fmt(r['volt'])} V / {fmt(r['curr'])} A", "~20 A (1 kg)", ""],
        ["Cong suat treo (W)", fmt(r["power"], 0), "~445 W (1 kg), ~285 W (0 kg)", ""],
        ["Dao dong do cao (do lech chuan, m)", fmt(r["alt_std"], 3), "vai cm", dat(r["alt_std"] < 0.10)],
    ]
    write_md(out / "ket_qua.md", "T1.1 Treo 10 m", [
        f"Model: `{model}` ({mass:g} kg). Backend: {args.backend}. Cua so do: 10 s sau khi treo den luc ha canh.",
        md_table(["Dai luong", "Do duoc", "Ket qua chuan", "Danh gia"], rows),
        "![T1.1](T1.1_treo.png)"])
    return True


def _mass(model):
    import json
    return json.loads((MODELS_DIR / model).read_text())["mass"]


# =========================================================== T1.2 PWM theo dong tac
DONG_TAC = [
    ("Len", (0, 0, -1.5, None), "tong", +1),
    ("Xuong", (0, 0, 1.5, None), "tong", -1),
    ("Tien", (4, 0, 0, None), "sau_truoc", +1),
    ("Lui", (-4, 0, 0, None), "sau_truoc", -1),
    ("Ngang phai", (0, 4, 0, None), "trai_phai", +1),
    ("Ngang trai", (0, -4, 0, None), "trai_phai", -1),
    ("Xoay phai", (0, 0, 0, math.radians(30)), "ccw_cw", +1),
    ("Xoay trai", (0, 0, 0, -math.radians(30)), "ccw_cw", -1),
]
HIEU_SO = [("tong", "Tong ga (M1+M2+M3+M4)/4"),
           ("sau_truoc", "Sau - truoc (M2+M4)/2-(M1+M3)/2"),
           ("trai_phai", "Trai - phai (M2+M3)/2-(M1+M4)/2"),
           ("ccw_cw", "CCW - CW (M1+M2)/2-(M3+M4)/2")]


def hieu_so(m):
    m1, m2, m3, m4 = m
    return {"tong": (m1 + m2 + m3 + m4) / 4,
            "sau_truoc": (m2 + m4) / 2 - (m1 + m3) / 2,
            "trai_phai": (m2 + m3) / 2 - (m1 + m4) / 2,
            "ccw_cw": (m1 + m2) / 2 - (m3 + m4) / 2}


def _giu_vel(sim, v, seconds, body=True):
    end = time.time() + seconds
    while time.time() < end:
        sim.vel(v[0], v[1], v[2], v[3], body=body)
        sim.sleep(0.2)


def _pha_tang_toc(att, truc, tb):
    """Khoang thoi gian goc nghieng doi tu 5% den 50% muc tieu sau khi bat dau dong tac (None neu khong thay)."""
    truoc = L.col(L.window(att, tb - 3, tb), truc)
    seg = L.window(att, tb - 0.5, tb + 3)
    if not truoc or not seg:
        return None
    goc0 = sum(truoc) / len(truoc)
    d = max((r[truc] - goc0 for r in seg), key=abs)
    if abs(d) < 3:
        return None
    t5 = next(r["t"] for r in seg if (r[truc] - goc0) / d > 0.05)
    t50 = next(r["t"] for r in seg if (r[truc] - goc0) / d > 0.5)
    return (t5, max(t50, t5 + 0.1))


def t12(out, args):
    marks = []
    with Sim(out, "T1.2", backend=args.backend, model=args.model or model_file(1.0), live=args.live,
             world=args.world_for(1.0) if args.backend == "gz" else None, gui=args.gui) as sim:
        bay_len(sim, 20)
        for ten, v, _, _ in DONG_TAC:
            print(f"  Dong tac: {ten}", flush=True)
            _giu_vel(sim, (0, 0, 0, None), 5)
            tb = sim.boot_s()
            _giu_vel(sim, v, 6)
            te = sim.boot_s()
            marks.append((ten, tb, te))
        _giu_vel(sim, (0, 0, 0, None), 4)
        sim.land_wait()
    d = L.load(sim.bin, ["RCOU", "ATT"])
    rcou, att = d["RCOU"], d["ATT"]
    rows, ok_all = [], True
    fig, axs = plt.subplots(2, 4, figsize=(16, 7), sharey=True)
    for (ten, tb, te), (_, _, chinh, dau), ax in zip(marks, DONG_TAC, axs.flat):
        base = hieu_so(L.motor_pwm(L.window(rcou, tb - 3, tb)))
        # Luc tang toc: lay gia tri dinh (lech lon nhat) trong 1,5 s dau. Hieu so nghieng chi xuat hien
        # thoang qua khi drone doi goc, trung binh ca doan gan bang 0.
        mau = [hieu_so([r[f"C{i}"] for i in range(1, 5)]) for r in L.window(rcou, tb, tb + 1.5)]
        acc = {k: max((m[k] for m in mau), key=lambda x: abs(x - base[k])) if mau else base[k]
               for k, _ in HIEU_SO}
        # Tien/lui/ngang: dinh trong 1,5 s dau co the la xung ham (dong co doi chieu de dung quay o goc dich),
        # cung do lon voi xung khoi dong nen dau dinh lan lon. Lay trung binh trong pha tang toc goc
        # (goc doi tu 5% den 50% muc tieu): luc do mo-men phai cung chieu chuyen dong.
        truc = {"sau_truoc": "Pitch", "trai_phai": "Roll"}.get(chinh)
        if truc:
            pha = _pha_tang_toc(att, truc, tb)
            if pha:
                w = L.window(rcou, *pha)
                if w:
                    acc[chinh] = hieu_so(L.motor_pwm(w))[chinh]
        steady = hieu_so(L.motor_pwm(L.window(rcou, te - 3, te)))
        cells = []
        for k, _ in HIEU_SO:
            a, s = acc[k] - base[k], steady[k] - base[k]
            txt = f"{a:+.0f} / {s:+.0f}"
            cells.append(f"**{txt}**" if k == chinh else txt)
        ok = (acc[chinh] - base[chinh]) * dau > 0
        ok_all &= ok
        rows.append([ten] + cells + [dat(ok)])
        w = L.window(rcou, tb - 3, te + 3)
        for i in range(1, 5):
            ax.plot([r["t"] - tb for r in w], L.col(w, f"C{i}"), label=f"M{i}")
        ax.axvspan(0, te - tb, color="0.9")
        ax.set_title(ten)
        ax.grid(alpha=0.3)
    axs[0][0].legend(ncol=2, fontsize=8)
    for ax in axs[1]:
        ax.set_xlabel("s (0 = bat dau dong tac)")
    for ax in axs[:, 0]:
        ax.set_ylabel("PWM (us)")
    fig.suptitle("T1.2 PWM 4 dong co theo 8 dong tac")
    fig.tight_layout()
    fig.savefig(out / "T1.2_pwm_dong_tac.png", dpi=120)
    plt.close(fig)
    write_md(out / "ket_qua.md", "T1.2 PWM theo dong tac", [
        "Moi o: hieu so PWM (us) so voi luc treo truoc dong tac, **luc tang toc / luc bay deu (3 s cuoi)**. "
        "Luc tang toc: gia tri dinh trong 1,5 s dau; rieng hieu so chinh cua tien, lui, ngang lay trung binh trong pha "
        "tang toc goc (goc nghieng doi tu 5% den 50% muc tieu), vi ngay sau do dong co doi chieu de ham quay. "
        "O in dam la hieu so chinh; dat khi dau cua no dung (do lon khong can khop).",
        "Thu tu dong co ArduPilot Quad X: M1 truoc-phai (CCW), M2 sau-trai (CCW), M3 truoc-trai (CW), "
        "M4 sau-phai (CW).",
        md_table(["Dong tac"] + [h for _, h in HIEU_SO] + ["Danh gia"], rows),
        f"Tong ket: {dat(ok_all)}",
        "![T1.2](T1.2_pwm_dong_tac.png)"])
    return ok_all


# =========================================================== T1.3 Nghieng 1/cos
GOC = [10, 20, 30]


def _giu_att(sim, pitch, seconds, yaw):
    end = time.time() + seconds
    while time.time() < end:
        sim.att(0, pitch, yaw)
        sim.sleep(0.1)


def t13(out, args):
    marks = []
    with Sim(out, "T1.3", backend=args.backend, model=args.model or model_file(1.0), live=args.live,
             extra_params={"FENCE_ENABLE": 0},
             world=args.world_for(1.0) if args.backend == "gz" else None, gui=args.gui) as sim:
        bay_len(sim, 20)
        yaw = math.degrees(sim.last["ATTITUDE"].yaw) if "ATTITUDE" in sim.last else 0
        for g in GOC:
            print(f"  Nghieng {g} do", flush=True)
            _giu_vel(sim, (0, 0, 0, None), 6, body=False)
            th = sim.boot_s()
            _giu_att(sim, -g, 5, yaw)     # chuc mui (tien)
            t_mid = sim.boot_s()
            _giu_att(sim, g, 5, yaw)      # ngoc mui (phanh)
            te = sim.boot_s()
            marks.append((g, th, t_mid, te))
            _giu_vel(sim, (0, 0, 0, None), 8, body=False)
        sim.land_wait()
    d = L.load(sim.bin, ["RCOU", "ATT", "CTUN", "GPS"])
    rows, meas, ok_all = [], [], True
    NGUONG = 5  # %: doc ghi "lech 1/cos theta duoi vai %"
    # Gazebo (LiftDrag): o 30 do, bay ~7-9 m/s, khi thoi doc truc qua dia lam canh mat luc. Mo hinh canh khop
    # du lieu UIUC (sim/canh_quat.py) du doan +9..+15%, chuan Gazebo cua nhom +6%: chap nhan 0 < lech < 15%.
    NGUONG_30_GZ = 15

    def tf(rows_):
        return L.mean(sum(thrust_frac_vatly(r[f"C{i}"], args.backend) for i in range(1, 5)) for r in rows_)

    for g, th, tm, te in marks:
        base = tf(L.window(d["RCOU"], th - 3, th))
        win = L.window(d["RCOU"], th + 2, tm) + L.window(d["RCOU"], tm + 2, te)
        att = L.window(d["ATT"], th + 2, tm) + L.window(d["ATT"], tm + 2, te)
        ti = L.mean(abs(L.tilt_deg(r["Roll"], r["Pitch"])) for r in att)
        ratio = tf(win) / base
        ly = 1 / math.cos(math.radians(ti))
        err = (ratio - ly) / ly * 100
        alt_drop = L.std(L.col(L.window(d["CTUN"], th, te), "Alt"))
        gps = L.window(d["GPS"], th + 2, tm) + L.window(d["GPS"], tm + 2, te)
        v_tb = L.mean(L.col(gps, "Spd")) if gps else float("nan")
        if args.backend == "gz" and g >= 30:
            ok = 0 < err < NGUONG_30_GZ
        else:
            ok = abs(err) < NGUONG
        ok_all &= ok
        meas.append((ti, ratio))
        rows.append([g, fmt(ti, 1), fmt(v_tb, 1), fmt(ratio, 3), fmt(ly, 3), f"{err:+.1f}%", fmt(alt_drop, 2),
                     dat(ok)])
    xs = [i * 0.5 for i in range(0, 71)]
    fig, ax = plt.subplots(figsize=(7, 5))
    ax.plot(xs, [1 / math.cos(math.radians(x)) for x in xs], label="Ly thuyet 1/cos(theta)")
    ax.plot([m[0] for m in meas], [m[1] for m in meas], "o", ms=8, label=f"Do ({args.backend})")
    ax.set_xlabel("Goc nghieng (do)")
    ax.set_ylabel("Luc day / luc day treo")
    ax.grid(alpha=0.3)
    ax.legend()
    ax.set_title("T1.3 Luc day can de giu do cao khi nghieng")
    fig.tight_layout()
    fig.savefig(out / "T1.3_luc_day_theo_goc.png", dpi=130)
    plt.close(fig)

    fig, ax = plt.subplots(3, 1, figsize=(10, 8), sharex=True)
    ax[0].plot(L.col(d["ATT"], "t"), L.col(d["ATT"], "Pitch"))
    ax[0].set_ylabel("Pitch (do)")
    ax[1].plot(L.col(d["CTUN"], "t"), L.col(d["CTUN"], "Alt"))
    ax[1].set_ylabel("Do cao (m)")
    ax[2].plot(L.col(d["RCOU"], "t"), [sum(thrust_frac_vatly(r[f"C{i}"], args.backend) for i in range(1, 5)) / 4
                                       for r in d["RCOU"]])
    ax[2].set_ylabel("Ti le luc day TB")
    ax[2].set_xlabel("s")
    for a in ax:
        a.grid(alpha=0.3)
    fig.suptitle("T1.3 Dien bien khi nghieng 10, 20, 30 do")
    fig.tight_layout()
    fig.savefig(out / "T1.3_dien_bien.png", dpi=120)
    plt.close(fig)
    write_md(out / "ket_qua.md", "T1.3 Nghieng giu do cao (1/cos theta)", [
        ("Luc day tinh tu PWM: toc do canh ti le PWM, luc day ti le binh phuong toc do (LiftDrag), "
         if args.backend == "gz" else
         "Luc day tinh tu PWM qua duong cong ga cua ArduPilot (MOT_THST_EXPO = 0,7, spin 0,15-0,95), ")
        + "chia cho luc day luc treo ngay truoc do. Do trong 3 s on dinh cua ca pha chuc mui va pha phanh.",
        md_table(["Lenh (do)", "Nghieng do (do)", "Toc do TB (m/s)", "Luc day do", "1/cos", "Lech",
                  "Dao dong do cao (m)", "Danh gia"], rows),
        f"Tong ket: {dat(ok_all)} (nguong lech < {NGUONG}%"
        + (f"; Gazebo 30 do: 0 < lech < {NGUONG_30_GZ}%" if args.backend == "gz" else "")
        + "; 30 do can them khoang 15% luc)",
        ("Luc day do cao hon 1/cos theta khi bay nhanh: chuc mui bay toi thi khi thoi doc truc qua dia canh, "
         "goc tan la canh giam nen moi vong quay sinh it luc hon. Canh that cung vay (du lieu UIUC, "
         "sim/canh_quat.py du doan +2% o 20 do, +9..+15% o 30 do)."
         if args.backend == "gz" else
         "Luc day do thap hon 1/cos theta khi bay nhanh la do model SITL: luc can than (SIM_Frame, areaCd) "
         "tinh theo tung truc than ke ca truc Z, nen khi chuc mui bay nhanh, luc can truc Z do mot phan "
         "trong luong. Goc cang lon, toc do cang cao, lech cang nhieu."),
        "![T1.3](T1.3_luc_day_theo_goc.png)", "![T1.3 dien bien](T1.3_dien_bien.png)"])
    return ok_all


# =========================================================== T1.4 Treo theo tai
def t14(out, args):
    rows, pts = [], []
    for tai in TAI_KG:
        model = model_file(tai)
        name = f"T1.4_tai{tai:g}"
        print(f"  Tai {tai:g} kg ({model})", flush=True)
        with Sim(out, name, backend=args.backend, model=model,
                 world=args.world_for(tai) if args.backend == "gz" else None, gui=args.gui) as sim:
            t0, t1 = bay_treo(sim)
        r = phan_tich_treo(sim.bin, t0, t1)
        t_bay = 0.8 * 6.0 / r["curr"] * 60 if r["curr"] and r["curr"] > 0 else float("nan")
        pts.append((tai, r["thh"], r["pwm_tb"]))
        rows.append([f"{tai:g}", f"{M_KHONG_TAI + tai:g}", fmt(r["thh"], 3), fmt(chuan_hover(tai), 3),
                     fmt(r["pwm_tb"], 0), fmt(r["curr"], 1), fmt(r["power"], 0), fmt(t_bay, 1)])
    slope = (pts[-1][1] - pts[0][1]) / (TAI_KG[-1] - TAI_KG[0])
    fig, ax = plt.subplots(1, 2, figsize=(12, 4.5))
    ax[0].plot(TAI_KG, [p[1] for p in pts], "o-", label=f"Do ({args.backend})")
    ax[0].plot(TAI_KG, [chuan_hover(t) for t in TAI_KG], "--", label="Ly thuyet m/(4*3,29 kg)")
    ax[0].set_xlabel("Tai (kg)")
    ax[0].set_ylabel("MOT_THST_HOVER")
    ax[0].legend()
    ax[1].plot(TAI_KG, [p[2] for p in pts], "s-")
    ax[1].set_xlabel("Tai (kg)")
    ax[1].set_ylabel("PWM treo (us)")
    for a in ax:
        a.grid(alpha=0.3)
    fig.suptitle("T1.4 Ga treo theo khoi luong tai")
    fig.tight_layout()
    fig.savefig(out / "T1.4_treo_theo_tai.png", dpi=130)
    plt.close(fig)
    ok = pts[0][1] < pts[-1][1] and 0.05 < slope < 0.10
    note = ("Gazebo khong mo phong pin: dong, cong suat bang 0 va thoi gian bay la nan."
            if args.backend == "gz" else "Thoi gian bay uoc tinh = 80% x 6 Ah / dong treo.")
    write_md(out / "ket_qua.md", "T1.4 Ga treo theo khoi luong tai", [
        md_table(["Tai (kg)", "m (kg)", "MOT_THST_HOVER", "Ly thuyet", "PWM treo (us)", "Dong (A)",
                  "Cong suat (W)", "Thoi gian bay (phut)"], rows),
        f"Moi 1 kg tai them ga treo tang {slope:.3f} (chuan khoang 0,075). Tong ket: {dat(ok)}",
        note, "![T1.4](T1.4_treo_theo_tai.png)"])
    return ok


# =========================================================== T1.5 Mission chuan
WAYPOINTS = DOCS_DIR / "T1.5_mission.waypoints"


def doc_waypoints(path):
    items = []
    lines = path.read_text().strip().splitlines()
    assert lines[0].startswith("QGC WPL")
    for ln in lines[1:]:
        f = ln.split("\t")
        items.append({"seq": int(f[0]), "current": int(f[1]), "frame": int(f[2]), "cmd": int(f[3]),
                      "p": [float(x) for x in f[4:8]], "x": float(f[8]), "y": float(f[9]),
                      "z": float(f[10]), "auto": int(f[11])})
    return items


def upload_mission(sim, items, timeout=20):
    m = sim.master
    m.mav.mission_count_send(sim.target[0], sim.target[1], len(items), 0)
    t0 = time.time()
    while time.time() - t0 < timeout:
        msg = m.recv_match(type=["MISSION_REQUEST", "MISSION_REQUEST_INT", "MISSION_ACK"], blocking=True,
                           timeout=1)
        if msg is None:
            continue
        if msg.get_type() == "MISSION_ACK":
            if msg.type != 0:
                raise RuntimeError(f"Nap mission loi, MISSION_ACK type={msg.type}")
            return
        it = items[msg.seq]
        m.mav.mission_item_int_send(sim.target[0], sim.target[1], it["seq"], it["frame"], it["cmd"],
                                    it["current"], it["auto"], *it["p"], int(it["x"] * 1e7),
                                    int(it["y"] * 1e7), it["z"], 0)
    raise RuntimeError("Nap mission qua lau")


def bay_mission(sim, on_drop=None, timeout=600):
    upload_mission(sim, doc_waypoints(WAYPOINTS))
    print("  Da nap mission, chuyen AUTO va Arm", flush=True)
    sim.set_mode("AUTO")
    sim.arm()
    dropped = {"t": None}

    def watch(msg):
        if msg.get_type() == "SERVO_OUTPUT_RAW" and msg.servo5_raw >= 1800 and dropped["t"] is None:
            dropped["t"] = sim.boot_s()
            print(f"  SERVO5 = {msg.servo5_raw} us: tha tai (do cao {sim.rel_alt():.2f} m)", flush=True)
            if on_drop:
                on_drop()
    sim.listeners.append(watch)
    t0 = time.time()
    last_print = 0
    while sim.armed() or time.time() - t0 < 5:
        sim.sleep(0.5)
        if time.time() - last_print > 10:
            n, e = sim.ne()
            print(f"  t={time.time() - t0:5.0f} s  {sim.mode():6s} Bac {n:6.1f} m  Dong {e:5.1f} m  "
                  f"cao {sim.rel_alt():5.1f} m  toc do {sim.ground_speed():.1f} m/s", flush=True)
            last_print = time.time()
        if time.time() - t0 > timeout:
            raise TimeoutError("Mission qua lau")
    return dropped["t"]


def phan_tich_mission(bin_path, has_battery=True):
    d = L.load(bin_path, ["POS", "GPS", "RCOU", "BAT", "ARM", "CTUN", "MODE"])
    pos = d["POS"]
    for r in pos:
        r["n"], r["e"] = ne_from_latlon(r["Lat"], r["Lng"])
        r["dist"] = math.hypot(r["n"], r["e"])
    arm = [r["t"] for r in d["ARM"] if r.get("ArmState") == 1]
    disarm = [r["t"] for r in d["ARM"] if r.get("ArmState") == 0]
    t_arm = arm[0] if arm else pos[0]["t"]
    t_dis = disarm[-1] if disarm else pos[-1]["t"]
    drop = next((r["t"] for r in d["RCOU"] if r.get("C5", 0) >= 1800), None)
    res = {"t_bay": t_dis - t_arm, "t_drop": drop, "pos": pos, "ctun": d["CTUN"]}
    if drop is not None:
        p = min(pos, key=lambda r: abs(r["t"] - drop))
        res["sai_so_D"] = math.hypot(p["n"] - D_NORTH, p["e"])
        res["cao_tha"] = L.at(d["CTUN"], drop, "Alt")
    else:
        res["sai_so_D"] = res["cao_tha"] = None
    t_end_out = drop if drop else t_dis
    leg = [r for r in pos if 40 < r["dist"] < D_NORTH - 40 and r["t"] < t_end_out]
    gps = [g for g in d["GPS"] if leg and leg[0]["t"] <= g["t"] <= leg[-1]["t"]]
    res["toc_do"] = L.mean(L.col(gps, "Spd"))
    res["cao_max"] = max(r["RelHomeAlt"] for r in pos)
    res["ha_canh_cach_H"] = pos[-1]["dist"]
    if has_battery and d["BAT"]:
        b = d["BAT"][-1]
        res["pin"] = b["RemPct"] if "RemPct" in b else 100 * (1 - b["CurrTot"] / 6000)
        res["mah"] = b["CurrTot"]
    else:
        res["pin"] = res["mah"] = None
    return res


def tieu_chi_mission(r):
    """7 tieu chi cua T1.5 (thong so nhiem vu GD1). Tra ve (rows, so_dat, tong)."""
    tc = [
        ("Thoi gian nhiem vu (phut)", fmt(r["t_bay"] / 60, 2), "<= 8", r["t_bay"] <= 480),
        ("Pin con lai (%)", fmt(r["pin"], 0), ">= 20 (chuan ~81)", None if r["pin"] is None else r["pin"] >= 20),
        ("Sai so vi tri luc tha so voi D (m)", fmt(r["sai_so_D"], 2), "<= 2",
         r["sai_so_D"] is not None and r["sai_so_D"] <= 2),
        ("Do cao luc tha (m)", fmt(r["cao_tha"], 2), "4 +/- 0,5",
         r["cao_tha"] is not None and abs(r["cao_tha"] - 4) <= 0.5),
        ("Toc do hanh trinh (m/s)", fmt(r["toc_do"], 2), "3-5", 3 <= r["toc_do"] <= 5),
        ("Do cao lon nhat (m)", fmt(r["cao_max"], 1), "<= 30", r["cao_max"] <= 30),
        ("Ha canh cach H (m)", fmt(r["ha_canh_cach_H"], 2), "<= 2", r["ha_canh_cach_H"] <= 2),
    ]
    rows, n_ok, n = [], 0, 0
    for ten, val, chuan, ok in tc:
        if ok is None:
            rows.append([ten, val, chuan, "Khong ap dung (khong co pin)"])
            continue
        n += 1
        n_ok += bool(ok)
        rows.append([ten, val, chuan, dat(ok)])
    return rows, n_ok, n


def ve_mission(r, path, title):
    pos = r["pos"]
    fig, ax = plt.subplots(1, 2, figsize=(13, 5))
    ax[0].plot([p["e"] for p in pos], [p["n"] for p in pos])
    ax[0].plot(0, 0, "ks", ms=9, label="H")
    ax[0].add_patch(plt.Circle((0, D_NORTH), 2, color="tab:orange", alpha=0.5))
    ax[0].plot(0, D_NORTH, "x", color="tab:orange", ms=10, label="D")
    if r["t_drop"]:
        p = min(pos, key=lambda q: abs(q["t"] - r["t_drop"]))
        ax[0].plot(p["e"], p["n"], "r*", ms=14, label="Tha tai")
    ax[0].set_xlabel("Dong (m)")
    ax[0].set_ylabel("Bac (m)")
    ax[0].set_xlim(-60, 60)
    ax[0].legend()
    ax[0].set_title("Quy dao")
    ax[1].plot([p["t"] for p in pos], [p["RelHomeAlt"] for p in pos])
    if r["t_drop"]:
        ax[1].axvline(r["t_drop"], color="r", ls="--", label="Tha tai")
        ax[1].legend()
    ax[1].set_xlabel("s")
    ax[1].set_ylabel("Do cao so voi H (m)")
    ax[1].set_title("Do cao")
    for a in ax:
        a.grid(alpha=0.3)
    fig.suptitle(title)
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)


def t15(out, args):
    with Sim(out, "T1.5", backend=args.backend, model=args.model or model_file(1.0), live=args.live,
             track=True) as sim:
        bay_mission(sim)
    r = phan_tich_mission(sim.bin)
    rows, n_ok, n = tieu_chi_mission(r)
    ve_mission(r, out / "T1.5_mission.png", "T1.5 Mission H -> D -> tha tai -> RTL")
    (out / "T1.5_mission.waypoints").write_text(WAYPOINTS.read_text())
    write_md(out / "ket_qua.md", "T1.5 Mission chuan H -> D -> tha tai -> RTL", [
        f"Mission: `docs/T1.5_mission.waypoints` (H = {HOME_LAT}, {HOME_LON}; D cach H {D_NORTH:g} m ve Bac). "
        f"Dung tai: {fmt(r['mah'], 0)} mAh.",
        md_table(["Tieu chi", "Do duoc", "Chuan", "Danh gia"], rows),
        f"**{n_ok}/{n} tieu chi dat.**", "![T1.5](T1.5_mission.png)"])
    return n_ok == n


# =========================================================== T1.6 Failsafe
FS_CASES = [
    ("mat_rc", "Mat RC", "RTL"),
    ("pin_yeu", "Pin yeu", "RTL"),
    ("pin_can", "Pin can", "LAND"),
    ("ra_fence", "Ra ngoai ban kinh fence", "RTL"),
    ("vuot_tran", "Vuot tran fence", "RTL"),
    ("vao_fence", "Bay thang vao fence 60 m", "TUONG"),
]


def _inject(sim, case):
    volt = sim.last["SYS_STATUS"].voltage_battery / 1000 if "SYS_STATUS" in sim.last else 25.0
    if case == "mat_rc":
        sim.set_param("SIM_RC_FAIL", 1)
    elif case == "pin_yeu":
        sim.set_param("BATT_LOW_VOLT", round(volt + 0.5, 1))
    elif case == "pin_can":
        sim.set_param("BATT_LOW_VOLT", round(volt + 0.6, 1))
        sim.set_param("BATT_CRT_VOLT", round(volt + 0.5, 1))
    elif case == "ra_fence":
        sim.set_param("FENCE_RADIUS", 60)
    elif case == "vuot_tran":
        sim.set_param("FENCE_ALT_MAX", 15)


def t16(out, args):
    rows, ok_all = [], True
    for case, ten, mong_doi in FS_CASES:
        print(f"  Failsafe: {ten}", flush=True)
        extra = {"FENCE_RADIUS": 60} if case == "vao_fence" else {}
        with Sim(out, f"T1.6_{case}", model=model_file(1.0), extra_params=extra, track=True) as sim:
            bay_len(sim, 20)
            max_d = 0.0
            if case == "vao_fence":
                end = time.time() + 40
                while time.time() < end:
                    sim.vel(4, 0, 0)
                    sim.sleep(0.3)
                    max_d = max(max_d, sim.dist_home())
                phan_ung, t_pu, fc_text = sim.mode(), None, "-"
                sim.set_mode("RTL")
            else:
                sim.wait(lambda: sim.dist_home() >= 100, 90, "bay toi 100 m",
                         every=(0.3, lambda: sim.vel(4, 0, 0)))
                n_txt = len(sim.statustext)
                t_inj = time.time()
                _inject(sim, case)
                try:
                    sim.wait(lambda: sim.mode() != "GUIDED", 40, "phan ung failsafe",
                             every=(0.3, lambda: sim.vel(4, 0, 0)))
                except TimeoutError:
                    pass
                t_pu = next((t - t_inj for t, md in sim.mode_changes if t >= t_inj and md != "GUIDED"), None)
                phan_ung = sim.mode()
                txt = [t for _, t in sim.statustext[n_txt:]]
                fc_text = next((t for t in txt if any(k in t.lower() for k in
                                ("failsafe", "fence", "battery", "radio", "throttle"))), txt[0] if txt else "-")
            end_wait = time.time() + 300
            while sim.armed() and time.time() < end_wait:
                sim.sleep(0.5)
                max_d = max(max_d, sim.dist_home())
            land_d = sim.dist_home()
        if case == "vao_fence":
            # "Tuong": lan dung dau tien (toc do < 0,3 m/s sau khi da bay qua 40 m) nam trong 55-60 m.
            # Lenh van day 4 m/s vao tuong suot 40 s nen sau do drone co the dap dinh cham 60 m -> RTL;
            # ghi rieng de minh bach.
            dung = next((r for r in sim.track_rows if r["y_bac"] > 40 and r["spd"] < 0.3), None)
            d_dung = dung["y_bac"] if dung else float("nan")
            ok = dung is not None and 55 <= d_dung <= 60
            phan_ung = (f"Dung o {d_dung:.1f} m nhu gap tuong; sau {40} s day tiep: "
                        f"{'cham fence, chuyen RTL' if phan_ung == 'RTL' else 'van giu ' + phan_ung}")
        else:
            ok = phan_ung == mong_doi
        ok_all &= ok
        rows.append([ten, fc_text, phan_ung, fmt(t_pu, 1), mong_doi, fmt(max_d, 1), fmt(land_d, 1), dat(ok)])
    write_md(out / "ket_qua.md", "T1.6 Failsafe", [
        "Moi chuyen: GUIDED, cat canh 20 m, bay ve Bac 4 m/s; toi 100 m thi gay su co. "
        "Pin yeu/pin can: nang BATT_LOW_VOLT/BATT_CRT_VOLT len tren dien ap hien tai "
        "(cho them BATT_LOW_TIMER 10 s). Ra ngoai fence: doi FENCE_RADIUS = 60 m khi drone dang o 100 m. "
        "Vuot tran: FENCE_ALT_MAX = 15 m khi dang bay 20 m. Bay vao fence: FENCE_RADIUS = 60 m tu dau.",
        md_table(["Truong hop", "FC bao", "Phan ung", "Thoi gian phan ung (s)", "Mong doi",
                  "Xa H nhat (m)", "Ha canh cach H (m)", "Danh gia"], rows),
        f"**{sum('DAT' == r[-1] for r in rows)}/{len(rows)} truong hop phan ung dung.**",
        "Luu y: fence 300 m, RTL 25 m chi la cau hinh mo phong; bay thu that dung bang failsafe cua bao cao."])
    return ok_all


# =========================================================== T1.7 Gio
GIO = [("Lang gio", 0.0, 0.0), ("5 m/s co giat", 5.0, 2.0), ("7 m/s deu", 7.0, 0.0)]


def _dat_gio(sim, spd, turb, state):
    if sim.backend == "gz":
        if turb > 0:
            state["giat"] = gz.GioGiat(spd, turb)
            state["giat"].start()
        else:
            gz.set_wind(spd)
    else:
        # SIM_WIND_T mac dinh giam gio theo can bac hai do cao (du toc do o 60 m): o 20 m chi con ~58%.
        # Dat 1 (khong giam) de drone chiu dung toc do gio danh nghia.
        sim.set_param("SIM_WIND_T", 1)
        sim.set_param("SIM_WIND_DIR", 0)       # gio thoi tu huong Bac
        sim.set_param("SIM_WIND_TURB", turb)
        sim.set_param("SIM_WIND_SPD", spd)


def _tat_gio(sim, state):
    if sim.backend == "gz":
        if state.get("giat"):
            state["giat"].stop()
        gz.set_wind(0)
    else:
        sim.set_param("SIM_WIND_SPD", 0)
        sim.set_param("SIM_WIND_TURB", 0)


def t17(out, args):
    rows = []
    res = []
    for ten, spd, turb in GIO:
        print(f"  Gio: {ten}", flush=True)
        name = f"T1.7_gio{spd:g}"
        with Sim(out, name, backend=args.backend, model=model_file(1.0),
                 world=args.world_for(1.0) if args.backend == "gz" else None, gui=args.gui) as sim:
            bay_len(sim, 20)
            st = {}
            _dat_gio(sim, spd, turb, st)
            sim.goto(0, 0, 20)
            sim.sleep(8)
            th0 = sim.boot_s()
            for _ in range(8):
                sim.goto(0, 0, 20)
                sim.sleep(2)
            th1 = sim.boot_s()
            tu0 = sim.boot_s()
            sim.goto_wait(100, 0, 20, tol=2, timeout=150)
            tu1 = sim.boot_s()
            sim.goto_wait(0, 0, 20, tol=2, timeout=150)
            _tat_gio(sim, st)
            sim.land_wait()
        d = L.load(sim.bin, ["ATT", "GPS", "POS"])
        hov = L.window(d["ATT"], th0, th1)
        tilt_h = L.mean(L.tilt_deg(r["Roll"], r["Pitch"]) for r in hov)
        posh = L.window(d["POS"], th0, th1)
        ne = [ne_from_latlon(r["Lat"], r["Lng"]) for r in posh]
        dao_dong = math.sqrt(L.std([p[0] for p in ne]) ** 2 + L.std([p[1] for p in ne]) ** 2)
        up = [r for r in L.window(d["POS"], tu0, tu1) if 20 < ne_from_latlon(r["Lat"], r["Lng"])[0] < 80]
        if up:
            ta, tb = up[0]["t"], up[-1]["t"]
            v_up = L.mean(L.col(L.window(d["GPS"], ta, tb), "Spd"))
            tilt_up = L.mean(L.tilt_deg(r["Roll"], r["Pitch"]) for r in L.window(d["ATT"], ta, tb))
        else:
            v_up = tilt_up = float("nan")
        res.append((spd, tilt_h, tilt_up, v_up))
        rows.append([ten, fmt(tilt_h, 1), fmt(dao_dong, 2), fmt(v_up, 2), fmt(tilt_up, 1)])
    fig, ax = plt.subplots(figsize=(7, 4.5))
    ax.bar([r[0] - 0.3 for r in res], [r[1] for r in res], width=0.6, label="Nghieng khi treo")
    ax.bar([r[0] + 0.3 for r in res], [r[2] for r in res], width=0.6, label="Nghieng khi bay nguoc gio")
    ax.axhline(30, color="r", ls="--", label="ANGLE_MAX 30 do")
    ax.set_xlabel("Gio (m/s)")
    ax.set_ylabel("Goc nghieng (do)")
    ax.legend()
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(out / "T1.7_gio.png", dpi=130)
    plt.close(fig)
    write_md(out / "ket_qua.md", f"T1.7 Gio ({args.backend})", [
        "Gio thoi tu huong Bac; bat sau khi cat canh, tat truoc khi ha canh. "
        "Bay nguoc gio = bay tu H len 100 m ve Bac (WP_SPD 4 m/s); do o doan 20-80 m.",
        md_table(["Truong hop", "Nghieng khi treo (do)", "Dao dong vi tri khi treo (m)",
                  "Toc do nguoc gio (m/s)", "Nghieng khi bay nguoc gio (do)"], rows),
        "Ket qua chuan cua nhom (Tang 1): lang gio bay 4 m/s nghieng 8,5 do; treo gio 5 m/s nghieng ~11 do; "
        "nguoc gio 7 m/s cham tran 30 do va chi dat ~3,3 m/s. Gazebo: 8,8 / 11,0 / 23,5 do, 4 m/s.",
        "![T1.7](T1.7_gio.png)"])
    return True


# =========================================================== T1.8 Bang thong MAVLink
SR_CAU_HINH = {
    "Mission Planner mac dinh": {"RAW_SENS": 2, "EXT_STAT": 2, "RC_CHAN": 2, "RAW_CTRL": 0, "POSITION": 2,
                                 "EXTRA1": 4, "EXTRA2": 4, "EXTRA3": 2, "PARAMS": 0, "ADSB": 0},
    "Tiet kiem": {"RAW_SENS": 0, "EXT_STAT": 1, "RC_CHAN": 0, "RAW_CTRL": 0, "POSITION": 1,
                  "EXTRA1": 2, "EXTRA2": 2, "EXTRA3": 1, "PARAMS": 0, "ADSB": 0},
}
RADIO_BPS = 57600 / 10  # 8N1: 10 bit moi byte
STREAM_ID = {"RAW_SENS": 1, "EXT_STAT": 2, "RC_CHAN": 3, "RAW_CTRL": 4, "POSITION": 6,
             "EXTRA1": 10, "EXTRA2": 11, "EXTRA3": 12}  # MAV_DATA_STREAM_*


def t18(out, args):
    from pymavlink import mavutil
    tables = []
    summary = []
    with Sim(out, "T1.8", model=model_file(1.0)) as sim:
        bay_len(sim, 10)
        port = sim.port0 + 3  # SERIAL2
        link = mavutil.mavlink_connection(f"tcp:127.0.0.1:{port}", source_system=254)
        # ArduPilot 4.7+ (ban ghim 4.7.2) doi SRn_* thanh MAV(n+1)_* (SR2_RAW_SENS -> MAV3_RAW_SENS); SR2_ cho ban 4.6
        try:
            sim.get_param("SR2_RAW_SENS", timeout=3)
            tien_to = "SR2_"
        except RuntimeError:
            tien_to = "MAV3_"
        for ten, sr in SR_CAU_HINH.items():
            for k, v in sr.items():
                sim.set_param(f"{tien_to}{k}", v)
            # ArduPilot moi chi doc SR/MAVn_* luc khoi dong; doi khi dang chay khong co tac dung. Gui
            # REQUEST_DATA_STREAM tren chinh cong do, giong cach Mission Planner xin du lieu.
            for k, v in sr.items():
                if k in STREAM_ID:
                    link.mav.request_data_stream_send(sim.target[0], sim.target[1], STREAM_ID[k], int(v),
                                                      1 if v > 0 else 0)
            sim.goto(0, 0, 10)
            t_end = time.time() + 3
            while time.time() < t_end:
                link.recv_match(blocking=True, timeout=0.1)
                sim.pump(0)
            counts, nbytes = {}, {}
            T = 20.0
            t0 = time.time()
            last_hb = 0
            while time.time() - t0 < T:
                if time.time() - last_hb > 1:
                    link.mav.heartbeat_send(mavutil.mavlink.MAV_TYPE_GCS, mavutil.mavlink.MAV_AUTOPILOT_INVALID,
                                            0, 0, 0)
                    sim.goto(0, 0, 10)
                    last_hb = time.time()
                # Doc het moi ban tin dang cho tren cong do (moi vong chi doc 1 ban tin thi pump() cua cong
                # chinh lam cham, dem thieu)
                m = link.recv_match(blocking=True, timeout=0.05)
                while m is not None:
                    if m.get_type() != "BAD_DATA":
                        t = m.get_type()
                        counts[t] = counts.get(t, 0) + 1
                        nbytes[t] = nbytes.get(t, 0) + len(m.get_msgbuf())
                    m = link.recv_match(blocking=False)
                sim.pump(0)
            total = sum(nbytes.values()) / T
            rows = sorted(([t, fmt(counts[t] / T, 1), fmt(nbytes[t] / T, 0),
                            fmt(100 * nbytes[t] / T / RADIO_BPS, 1)] for t in counts),
                          key=lambda r: -float(r[2]))
            tables.append(f"### {ten}\n\n" + ", ".join(f"{tien_to}{k}={v}" for k, v in sr.items()) + "\n\n" +
                          md_table(["Ban tin", "Hz", "byte/s", "% radio 57600"], rows) +
                          f"\n\n**Tong: {total:.0f} byte/s = {100 * total / RADIO_BPS:.1f}% bang thong.**")
            summary.append([ten, fmt(total, 0), fmt(100 * total / RADIO_BPS, 1)])
        link.close()
        sim.land_wait()
    pct = [float(r[2]) for r in summary]
    ok = 20 <= pct[0] <= 80 and pct[1] < pct[0]
    write_md(out / "ket_qua.md", "T1.8 Bang thong MAVLink", [
        "Do tren cong SERIAL2 cua SITL trong luc treo 10 m, moi cau hinh 20 s. "
        "Radio SiK 57600 baud = 5760 byte/s (8N1).",
        md_table(["Cau hinh", "byte/s", "% bang thong"], summary),
        "Ket qua chuan cua nhom: cau hinh mac dinh dung khoang 43%, con du cho lenh.",
        f"Danh gia: {dat(ok)} (mac dinh 20-80% bang thong va cau hinh tiet kiem dung it hon)",
        *tables])
    return ok


TESTS = {"t11": t11, "t12": t12, "t13": t13, "t14": t14, "t15": t15, "t16": t16, "t17": t17, "t18": t18}
