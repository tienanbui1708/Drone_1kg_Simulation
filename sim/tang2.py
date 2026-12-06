"""Cac bai rieng cua Tang 2 (vat ly Gazebo): T2.2 tai lech tam, T2.3 tha tai that.
T2.1 va cac bai kiem cheo dung lai ham cua tang1 voi backend='gz'.
"""
import math

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from . import gz, logread as L  # noqa: E402
from .common import Sim, dat, fmt, md_table, thrust_frac_vatly, write_md  # noqa: E402
from .tang1 import (bay_mission, bay_treo, phan_tich_mission, phan_tich_treo, tieu_chi_mission,  # noqa: E402
                    ve_mission)

ARM_XY = 0.325 / math.sqrt(2)
M_TONG = 3.9
LECH_MAC_DINH = [(0, 0), (1, 0), (2, 0), (0, 2), (2, 2)]


def t22(out, args):
    lechs = args.offsets or LECH_MAC_DINH
    if (0, 0) not in lechs:
        lechs = [(0, 0)] + lechs
    res = {}
    for f, r in lechs:
        name = f"T2.2_lech_{f:g}_{r:g}"
        print(f"  Tai 1 kg lech (truoc {f:g} cm, phai {r:g} cm)", flush=True)
        world = args.world_for(1.0, (f, r))
        with Sim(out, name, backend="gz", world=world, gui=args.gui) as sim:
            t0, t1 = bay_treo(sim)
        tr = phan_tich_treo(sim.bin, t0, t1)
        att = L.window(L.load(sim.bin, ["ATT"])["ATT"], t0 + 10, t1)
        tr["roll"] = L.mean(L.col(att, "Roll"))
        tr["pitch"] = L.mean(L.col(att, "Pitch"))
        res[(f, r)] = tr
    goc = res[(0, 0)]["pwm"]
    rows = []
    ok_all = True
    for (f, r), tr in res.items():
        p = tr["pwm"]
        t = [thrust_frac_vatly(x, "gz") for x in p]
        # Tam trong luc lech: delta = m_tai * d / m_tong
        dx, dy = 1.0 * f / 100 / M_TONG, 1.0 * r / 100 / M_TONG
        do_tr = (t[0] + t[2]) / (t[1] + t[3])       # truoc (M1, M3) / sau (M2, M4)
        do_ph = (t[0] + t[3]) / (t[1] + t[2])       # phai (M1, M4) / trai (M2, M3)
        lt_tr = (ARM_XY + dx) / (ARM_XY - dx)
        lt_ph = (ARM_XY + dy) / (ARM_XY - dy)
        ok = abs(do_tr - lt_tr) < 0.01 and abs(do_ph - lt_ph) < 0.01 and abs(tr["roll"]) < 1 and \
            abs(tr["pitch"]) < 1
        ok_all &= ok
        rows.append([f"({f:g}, {r:g})", " / ".join(f"{x:.0f}" for x in p),
                     " / ".join(f"{x - g:+.0f}" for x, g in zip(p, goc)),
                     f"{do_tr:.4f} / {lt_tr:.4f}", f"{do_ph:.4f} / {lt_ph:.4f}",
                     f"{tr['roll']:+.2f} / {tr['pitch']:+.2f}", dat(ok)])
    fig, ax = plt.subplots(figsize=(9, 4.5))
    labels = [f"({f:g},{r:g})" for f, r in res]
    for i in range(4):
        ax.bar([k + (i - 1.5) * 0.2 for k in range(len(res))],
               [tr["pwm"][i] - goc[i] for tr in res.values()], width=0.2, label=f"M{i + 1}")
    ax.set_xticks(range(len(res)), labels)
    ax.set_xlabel("Lech tai (truoc, phai) cm")
    ax.set_ylabel("Chenh PWM so voi tai o giua (us)")
    ax.legend()
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(out / "T2.2_lech_tam.png", dpi=130)
    plt.close(fig)
    write_md(out / "ket_qua.md", "T2.2 Tai lech tam 1-2 cm (Gazebo)", [
        "Treo 10 m, tai 1 kg dat lech. Ty so luc day cap gan/cap xa so voi ly thuyet (a+D)/(a-D), "
        "a = 0,2298 m (nua canh hinh vuong cua khung 650 mm), D = 1 kg x lech / 3,9 kg.",
        md_table(["Lech (truoc, phai) cm", "PWM M1/M2/M3/M4", "Chenh so voi giua",
                  "Truoc/sau: do / ly thuyet", "Phai/trai: do / ly thuyet", "Roll / pitch (do)",
                  "Danh gia"], rows),
        f"Tong ket: {dat(ok_all)}. Chuan cua nhom: lech cheo 2 cm cho M1 khoang +12 us, M2 khoang -12 us.",
        "![T2.2](T2.2_lech_tam.png)"])
    return ok_all


def t23(out, args):
    world = args.world_for(1.0, (0, 0), name="tarot_runway.sdf")
    with Sim(out, "T2.3", backend="gz", world=world, gui=args.gui, track=True) as sim:
        def tha():
            ok = gz.detach_payload()
            print(f"  Gazebo: thao khop tai -> {'OK' if ok else 'LOI'}", flush=True)
        t_drop = bay_mission(sim, on_drop=tha)
    r = phan_tich_mission(sim.bin, has_battery=False)
    rows, n_ok, n = tieu_chi_mission(r)
    d = L.load(sim.bin, ["CTUN", "RCOU"])
    td = r["t_drop"] or t_drop
    # Moc: do cao dung luc tha (drone vua ha xuong 4 m, 2 s truoc do van dang ha nen khong lay trung binh).
    # Xet 3 s cho tai (truoc khi mission cho len lai 25 m).
    sau = L.window(d["CTUN"], td, td + 3)
    nay = max(L.col(sau, "Alt")) - L.at(d["CTUN"], td, "Alt")
    pwm_truoc = L.mean(L.motor_pwm(L.window(d["RCOU"], td - 2.5, td - 0.5)))
    pwm_sau = L.mean(L.motor_pwm(L.window(d["RCOU"], td + 2, td + 3)))
    thh_truoc = L.at(d["CTUN"], td - 0.5, "ThH")
    thh_cuoi = L.last(d["CTUN"], "ThH")
    ve_mission(r, out / "T2.3_mission.png", "T2.3 Mission Gazebo, tha tai 1 kg that")
    fig, ax = plt.subplots(3, 1, figsize=(9, 8), sharex=True)
    w = L.window(d["CTUN"], td - 8, td + 15)
    ax[0].plot([x["t"] - td for x in w], L.col(w, "Alt"))
    ax[0].set_ylabel("Do cao (m)")
    wr = L.window(d["RCOU"], td - 8, td + 15)
    for i in range(1, 5):
        ax[1].plot([x["t"] - td for x in wr], L.col(wr, f"C{i}"), label=f"M{i}")
    ax[1].legend(ncol=4)
    ax[1].set_ylabel("PWM (us)")
    ax[2].plot([x["t"] - td for x in w], L.col(w, "ThH"))
    ax[2].set_ylabel("MOT_THST_HOVER")
    ax[2].set_xlabel("s (0 = luc tha)")
    for a in ax:
        a.axvline(0, color="r", ls="--")
        a.grid(alpha=0.3)
    fig.suptitle("T2.3 Tha tai 1 kg o D")
    fig.tight_layout()
    fig.savefig(out / "T2.3_tha_tai.png", dpi=130)
    plt.close(fig)
    write_md(out / "ket_qua.md", "T2.3 Tha tai 1 kg that o D, roi RTL (Gazebo)", [
        md_table(["Dai luong", "Gia tri", "Chuan"], [
            ["Do cao nay len luc tha (m)", fmt(nay, 3), "khoang +0,09"],
            ["PWM TB truoc / sau tha (us)", f"{fmt(pwm_truoc, 0)} / {fmt(pwm_sau, 0)}", "giam ve muc khong tai"],
            ["MOT_THST_HOVER truoc tha / cuoi chuyen", f"{fmt(thh_truoc, 3)} / {fmt(thh_cuoi, 3)}",
             "tu hoc lai ve ~0,22-0,23"],
        ]),
        "### 7 tieu chi T1.5", md_table(["Tieu chi", "Do duoc", "Chuan", "Danh gia"], rows),
        f"**{n_ok}/{n} tieu chi dat** (Gazebo khong mo phong pin).",
        "![T2.3](T2.3_tha_tai.png)", "![mission](T2.3_mission.png)"])
    return n_ok == n


TESTS = {"t22": t22, "t23": t23}
