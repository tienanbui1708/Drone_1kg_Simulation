"""Sinh cac file model SITL (ArduPilot SIM_Frame JSON) cho Tarot 650 GD1.

Chay: python3 models/gen_models.py   (ghi de tarot650_<m>kg.json trong thu muc nay)

Moi tham so lay tu tab "Co so ly thuyet" va "Thong so nhiem vu bay" cua nhom:
  - Luc day toi da 1 dong co: 3290 g o 25 V, 2650 g o 22,2 V (Bang 4.3, canh 15x5,5)
  - Cong suat/dong treo day tai 3,9 kg: khoang 445 W / 20 A o 22,2 V
  - Cong suat treo ti le m^1,5 (285 W o 2,9 kg)
  - Pin 6S 6000 mAh, day 25,2 V
  - Canh 15 inch (D = 0,381 m), truc co so 650 mm

hoverThrOut la ti le luc day khi treo so voi luc day toi da o pin day (25,2 V):
  hoverThrOut = m / (4 * 3,29 kg)
ArduPilot hoc dung dai luong nay vao MOT_THST_HOVER.
"""
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent

T_MAX_25V_KG = 3.29      # Bang 4.3: full ga o 25 V
M_REF = 3.9              # MTOW thiet ke
I_HOVER_REF = 20.0       # A, treo day tai o 22,2 V
V_REF = 22.2
PROP_D = 0.381           # m, canh 15 inch

# Luc can khi bay: hieu chinh de lang gio bay 4 m/s nghieng 8,5 do (ket qua T1.7 cua nhom).
# SITL (SIM_Frame.cpp) cong hai thanh phan: luc can than areaCd*0,5*rho*v^2 va luc can dong luong canh
# quat mdrag*v*sqrt(T*rho*A)*cos(nghieng). refAngle quy dinh tong luc can o refSpd; tinh nguoc ra refAngle
# sao cho tong o 4 m/s dung bang m*g*tan(8,5 do).
REF_SPD = 10.0
MDRAG = 0.10
RHO = 1.225
G = 9.80665


def ref_angle(mass, v_cal=4.0, goc_cal=8.5):
    disc = 4 * math.pi * (PROP_D / 2) ** 2
    T = mass * G
    k_mom = MDRAG * math.sqrt(T * RHO * disc)          # N / (m/s), bo qua cos(nghieng) ~ 1
    f_cal = T * math.tan(math.radians(goc_cal))
    area_cd = (f_cal - k_mom * v_cal * math.cos(math.radians(goc_cal))) / (0.5 * RHO * v_cal ** 2)
    # o refSpd, SITL tinh momentum voi goc refAngle: giai lap
    a = 40.0
    for _ in range(50):
        f_ref = area_cd * 0.5 * RHO * REF_SPD ** 2 + k_mom * REF_SPD * math.cos(math.radians(a))
        a = math.degrees(math.atan(f_ref / T))
    return round(a, 1)


REF_ANGLE = ref_angle(M_REF)

# Momen quan tinh (kg.m^2): co dinh cho moi muc tai. Neu bo trong, SITL tu tinh ti le voi khoi luong
# (0,25 m (d/2)^2), con luc day toi da khong doi, nen drone cang nhe bo dieu khien cang manh tay va
# dao dong (do duoc o 2,9-3,65 kg: PWM nhay 1150-1725 us). Tai 1 kg treo duoi tam gan nhu khong them
# quan tinh, nen dung chung gia tri SITL tu tinh cho 3,9 kg (gia dinh, chua do tren khung that).
I_XX = round(M_REF * 0.25 * (0.65 / 2) ** 2, 4)
MOMENT_INERTIA = [I_XX, I_XX, round(2 * I_XX, 4)]

TAI_KG = [0.0, 0.25, 0.5, 0.75, 1.0]
M_KHONG_TAI = 2.9


def model(mass):
    return {
        "mass": round(mass, 3),
        "diagonal_size": 0.65,
        "refSpd": REF_SPD,
        "refAngle": REF_ANGLE,
        "refVoltage": V_REF,
        "refCurrent": round(I_HOVER_REF * (mass / M_REF) ** 1.5, 2),
        "refAlt": 0,
        "refTempC": 25,
        "refBatRes": 0.01,
        "maxVoltage": 25.2,
        "battCapacityAh": 6.0,
        "propExpo": 0.7,
        "refRotRate": 120,
        "hoverThrOut": round(mass / (4 * T_MAX_25V_KG), 4),
        "pwmMin": 1000,
        "pwmMax": 2000,
        "spin_min": 0.15,
        "spin_max": 0.95,
        "slew_max": 0,
        "disc_area": round(4 * math.pi * (PROP_D / 2) ** 2, 4),
        "mdrag_coef": MDRAG,
        "num_motors": 4,
        "moment_inertia": MOMENT_INERTIA,
    }


def ten_file(mass):
    return f"tarot650_{mass:g}kg.json"


def main():
    for tai in TAI_KG:
        m = M_KHONG_TAI + tai
        path = HERE / ten_file(m)
        path.write_text(json.dumps(model(m), indent=4) + "\n", encoding="utf-8")
        print(f"{path.name}: tai {tai:g} kg, hoverThrOut {model(m)['hoverThrOut']}")


if __name__ == "__main__":
    main()
