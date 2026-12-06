"""Doi chieu ly thuyet cho cac bai mo phong (khong can SITL).

    python3 -m sim.ly_thuyet

In ra:
  1. Ga treo du doan theo khoi luong: MOT_THST_HOVER = m / (4 Tmax), Tmax = 3,29 kgf (25 V).
  2. PWM treo du doan tu MOT_THST_EXPO = 0,7 (ArduPilot) va tu luat T ~ n^2 (Gazebo).
  3. Luc day can khi nghieng: 1/cos(theta).
  4. Cong suat va thoi gian treo (P ~ m^1,5, 445 W o 3,9 kg).
"""
import math

from .common import pwm_from_thrust

T_MAX = 3.29
P_REF, M_REF, V_NOM = 445.0, 3.9, 22.2
E_DUNG = 0.8 * 133.2  # Wh, du phong 20%


def main():
    print("1-2. Treo theo khoi luong")
    print(f"{'Tai':>5} {'m':>5} {'THST_HOVER':>11} {'PWM SITL':>9} {'PWM Gazebo':>11} {'P treo':>7} {'t treo':>7}")
    for tai in (0, 0.25, 0.5, 0.75, 1.0):
        m = 2.9 + tai
        h = m / (4 * T_MAX)
        pwm_sitl = pwm_from_thrust(h)
        pwm_gz = 1000 + 1000 * math.sqrt(h)
        p = P_REF * (m / M_REF) ** 1.5
        t = E_DUNG / p * 60
        print(f"{tai:5.2f} {m:5.2f} {h:11.3f} {pwm_sitl:9.0f} {pwm_gz:11.0f} {p:6.0f}W {t:5.1f}ph")
    print("\n3. Luc day khi nghieng giu do cao")
    for g in (10, 20, 30):
        print(f"  {g:2d} do: 1/cos = {1 / math.cos(math.radians(g)):.3f} (+{(1 / math.cos(math.radians(g)) - 1) * 100:.1f}%)")
    print("\n4. Mission T1.5 (bay 250 m di + 250 m ve o 4 m/s, ha/len 21 m, cho 3 s)")
    t_bay = 2 * 250 / 4 + 2 * 21 / 1.5 + 2 * 25 / 2.5 + 3
    print(f"  Thoi gian uoc tinh khoang {t_bay / 60:.1f} phut (chuan nhom: 3,7 phut, <= 8 phut)")


if __name__ == "__main__":
    main()
