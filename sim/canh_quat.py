"""Hieu chinh canh quat Gazebo (LiftDrag) theo du lieu that UIUC.

Mo hinh canh (phan tu canh + dong luong, van toc cam ung Glauert):
    T = c * U^2 * (beta - v_tong / U),  v_tong = van toc doc truc qua dia (tu do + cam ung)
  U: van toc la canh o 0,75R. beta, c khop voi du lieu UIUC (bay doc truc, J = V/(nD)).
LiftDrag cua Gazebo khong co van toc cam ung: T = c U^2 (a0 - V_doc_truc / U).
Tu mo hinh that suy ra T1.3 (ga can / ga treo x cos theta - 1) roi chon a0 cho LiftDrag cho cung ket qua.

    python3 -m sim.canh_quat
"""
import math
from pathlib import Path

RHO = 1.225
G = 9.81
DATA = Path(__file__).resolve().parent.parent / "docs" / "canh_quat"


def doc_uiuc(ten):
    rows = []
    for line in (DATA / ten).read_text().splitlines():
        p = line.split()
        if len(p) == 4 and p[0][0].isdigit():
            rows.append((float(p[0]), float(p[1])))
    return rows


def v_cam_ung(T, A, v_truc, v_ngang):
    """Glauert: v_i = T / (2 rho A sqrt(v_ngang^2 + (v_truc + v_i)^2)), v_truc > 0 khi khi di vao mat tren dia."""
    vh2 = T / (2 * RHO * A)
    vi = math.sqrt(max(vh2, 1e-9))
    for _ in range(200):
        vi_moi = vh2 / math.sqrt(v_ngang ** 2 + (v_truc + vi) ** 2)
        vi = 0.5 * vi + 0.5 * vi_moi
    return vi


def luc_day(c, beta, U, A, v_truc, v_ngang):
    """Giai T = c U^2 (beta - (v_truc + v_i(T))/U)."""
    T = c * U * U * beta * 0.5
    for _ in range(200):
        vi = v_cam_ung(max(T, 1e-6), A, v_truc, v_ngang)
        T_moi = c * U * U * (beta - (v_truc + vi) / U)
        T = 0.5 * T + 0.5 * max(T_moi, 1e-6)
    return T


def khop_uiuc(ten, D, rpm, ct0, j_max=0.30):
    """Tim beta sao cho CT(J)/CT0 cua mo hinh khop du lieu (bay doc truc). Tra ve (beta, sai so RMS)."""
    n = rpm / 60
    R = D / 2
    A = math.pi * R * R
    U = 2 * math.pi * n * 0.75 * R
    T0 = ct0 * RHO * n * n * D ** 4
    data = [(j, ct) for j, ct in doc_uiuc(ten) if j <= j_max]
    vh = math.sqrt(T0 / (2 * RHO * A))

    def rms(beta):
        c = T0 / (U * U * (beta - vh / U))   # treo: T0 = c U^2 (beta - vh/U)
        err = sum((luc_day(c, beta, U, A, j * n * D, 0.0) / T0 - ct / ct0) ** 2 for j, ct in data)
        return math.sqrt(err / len(data))

    lo, hi = vh / U + 0.005, 2.0       # sai so theo beta co mot cuc tieu: tim tam phan
    for _ in range(40):
        m1, m2 = lo + (hi - lo) / 3, hi - (hi - lo) / 3
        if rms(m1) < rms(m2):
            hi = m2
        else:
            lo = m1
    beta = 0.5 * (lo + hi)
    return beta, rms(beta), U, vh


def t13_that(beta_u, khoi_luong, D, U_treo, goc, v):
    """Ti le (omega/omega_treo)^2 * cos(theta) - 1 khi nghieng goc (do), bay ngang v m/s.
    beta_u: beta*U_treo (m/s), khong doi khi doi toc do quay vi beta la goc hinh hoc."""
    A = math.pi * (D / 2) ** 2
    th = math.radians(goc)
    Th = khoi_luong * G / 4
    beta = beta_u / U_treo
    vh = math.sqrt(Th / (2 * RHO * A))
    c = Th / (U_treo ** 2 * (beta - vh / U_treo))
    T_can = Th / math.cos(th)
    lo, hi = 0.5 * U_treo, 2.0 * U_treo
    for _ in range(80):
        U = 0.5 * (lo + hi)
        if luc_day(c, beta, U, A, v * math.sin(th), v * math.cos(th)) < T_can:
            lo = U
        else:
            hi = U
    return (U / U_treo) ** 2 * math.cos(th) - 1


def main():
    print("1) Khop du lieu UIUC (bay doc truc, J <= 0,30)")
    canh = {}
    for ten, D, rpm, ct0, nhan in [("apce_14x7_4015.txt", 14 * 0.0254, 4015, 0.094392, "APC 14x7"),
                                   ("apce_16x8_3994.txt", 16 * 0.0254, 3994, 0.092172, "APC 16x8")]:
        beta, rms, U, vh = khop_uiuc(ten, D, rpm, ct0)
        canh[nhan] = (beta, D)
        print(f"   {nhan}: beta = {beta:.4f} rad, U(0,75R) = {U:.1f} m/s, v_h = {vh:.2f} m/s, RMS = {rms * 100:.1f}%")
    # Tarot 650: canh 15", 3,9 kg, toc do quay treo trong Gazebo ~444 rad/s
    D15 = 15 * 0.0254
    w_treo = 444.0
    U15 = w_treo * 0.75 * D15 / 2
    print(f"\n2) Du doan T1.3 cho canh 15\" (3,9 kg, omega treo {w_treo:.0f} rad/s, U = {U15:.1f} m/s)")
    print("   Gia dinh: goc beta ty le buoc/duong kinh (P/D) cua canh 15x5,5 = 0,367; 14x7, 16x8: 0,5.")
    ket = {}
    for nhan, (beta, D) in canh.items():
        b15 = beta * 0.367 / 0.5
        for goc, v in [(10, 2.5), (20, 5.0), (30, 7.0), (30, 9.0)]:
            e = t13_that(b15 * U15, 3.9, D15, U15, goc, v)
            ket.setdefault((goc, v), []).append(e)
            print(f"   {nhan} -> 15x5,5: nghieng {goc:2d} do, {v:.1f} m/s: lech {e * 100:+.1f}%")
    # LiftDrag: lech ~ v sin(theta) / (U_cp * a0), U_cp tai 0,7R
    U_cp = w_treo * 0.133
    print(f"\n3) a0 cua LiftDrag (U tai cp 0,133 m = {U_cp:.1f} m/s) de cho cung do lech")
    for (goc, v), es in ket.items():
        e = sum(es) / len(es)
        if e > 0:
            print(f"   {goc:2d} do, {v:.1f} m/s: lech that TB {e * 100:+.1f}% -> a0 = {v * math.sin(math.radians(goc)) / (U_cp * e):.2f} rad")


if __name__ == "__main__":
    main()
