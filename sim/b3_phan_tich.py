"""Phan tich B3 tu log SD cua tay dieu khien (EdgeTX, ELRS): so B, C, A' voi A theo trung vi.

    python sim/b3_phan_tich.py "A 10m=logs/LOGS_SD_Card_RC/MODEL01-...-160612.csv" "A 30m=..." ...

Nhan dang "<TH> <cu li>=<file>", TH la A, B, C hoac A'. Bo BO_DAU_S giay dau moi file (song on dinh).
Tieu chi (de xuat, nhom chot): RQly giam <= 2 %, 1RSS/2RSS/RSNR giam <= 3 dB so voi A cung cu li.
"""
import csv
import datetime as dt
import statistics as st
import sys

BO_DAU_S = 10.0
COT = ["RQly(%)", "1RSS(dB)", "2RSS(dB)", "RSNR(dB)", "TQly(%)", "TRSS(dB)"]
NGUONG = {"RQly(%)": 2, "1RSS(dB)": 3, "2RSS(dB)": 3, "RSNR(dB)": 3}


def doc(duong_dan):
    rows = list(csv.DictReader(open(duong_dan, encoding="utf-8")))
    t = [dt.datetime.fromisoformat(f"{r['Date']}T{r['Time']}") for r in rows]
    t0 = t[0]
    giu = [r for r, ti in zip(rows, t) if (ti - t0).total_seconds() >= BO_DAU_S]
    dt_mau = [(b - a).total_seconds() for a, b in zip(t, t[1:])]
    so = {c: [float(r[c]) for r in giu if r[c] not in ("", "0") or c.startswith("RSNR")] for c in COT}
    mat = sum(1 for r in giu if r["RQly(%)"] in ("", "0"))  # RQly 0 = mat lien ket
    return {"n": len(giu), "tu": t[0].strftime("%H:%M:%S"), "den": t[-1].strftime("%H:%M:%S"),
            "chu_ky": st.median(dt_mau) if dt_mau else 0, "mat": mat, "so": so,
            "tpwr": {r["TPWR(mW)"] for r in rows}, "rfmd": {r["RFMD"] for r in rows}}


def p10(x):
    x = sorted(x)
    return x[int(0.1 * (len(x) - 1))] if x else float("nan")


def main():
    ds = {}
    for arg in sys.argv[1:]:
        nhan, duong_dan = arg.split("=", 1)
        ds[nhan] = doc(duong_dan)
    for nhan, d in ds.items():
        print(f"== {nhan}: {d['tu']}-{d['den']}, {d['n']} mau sau khi bo {BO_DAU_S:.0f} s dau, "
              f"chu ky {d['chu_ky']:.2f} s, TPWR {sorted(d['tpwr'])} mW, RFMD {sorted(d['rfmd'])}, "
              f"mau RQly=0: {d['mat']}")
        for c in COT:
            x = d["so"][c]
            if x:
                print(f"   {c:9} trung vi {st.median(x):6.1f}  P10 {p10(x):6.1f}  min {min(x):6.1f}  max {max(x):6.1f}")
    # So voi A cung cu li
    for nhan, d in ds.items():
        th, cu_li = nhan.split(" ", 1)
        goc = ds.get(f"A {cu_li}")
        if th == "A" or goc is None:
            continue
        ket = []
        for c, ng in NGUONG.items():
            giam = st.median(goc["so"][c]) - st.median(d["so"][c])
            ket.append((c, giam, giam <= ng))
        dat = all(ok for _, _, ok in ket) and d["mat"] == 0
        print(f"== {nhan} so voi A {cu_li}: " + ", ".join(f"{c} giam {g:+.1f} ({'dat' if ok else 'KHONG DAT'})"
                                                     for c, g, ok in ket) + f" -> {'DAT' if dat else 'KHONG DAT'}")


if __name__ == "__main__":
    main()
