"""Diem vao chung cho moi bai mo phong.

    python3 -m sim.run t11                       # Tang 1, SITL rieng (cong 5770)
    python3 -m sim.run t11 live                  # cach B: SITL dang noi Mission Planner
    python3 -m sim.run t11 "" tarot650_2.9kg.json
    python3 -m sim.run t14 --backend gz          # T2.1 (T1.4 tren Gazebo)
    python3 -m sim.run t22 -- "0 0" "-2 0"      # T2.2: cac cap "truoc phai" (cm)
    python3 -m sim.run t23 [--gui]
    python3 -m sim.run ros2 --backend gz --ros-mode mission [--inject rc]
"""
import argparse
import importlib.util
import re
import shutil
import subprocess
import sys
import traceback

from .common import ROOT, KhongChay, new_run_dir
from . import tang1, tang2, tang3, tang_lua

TESTS = {**tang1.TESTS, **tang2.TESTS, **tang3.TESTS, **tang_lua.TESTS}
GZ_ONLY = {"t22", "t23"}

TEN_BAI = {"t11": "T1.1", "t12": "T1.2", "t13": "T1.3", "t14": "T1.4", "t15": "T1.5", "t16": "T1.6",
           "t17": "T1.7", "t18": "T1.8", "t22": "T2.2", "t23": "T2.3", "lua": "Lua"}


def _gen_world_module():
    spec = importlib.util.spec_from_file_location("gen_world", ROOT / "gazebo" / "gen_world.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def win_path(p):
    try:
        return subprocess.run(["wslpath", "-w", str(p)], capture_output=True, text=True).stdout.strip() or str(p)
    except FileNotFoundError:
        return str(p)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Chay bai mo phong Tarot 650 GD1")
    ap.add_argument("test", choices=sorted(TESTS))
    ap.add_argument("rest", nargs="*", help="'live', ten model .json, hoac cap lech \"truoc phai\" (T2.2)")
    ap.add_argument("--backend", choices=["sitl", "gz"], default=None)
    ap.add_argument("--gui", action="store_true", help="mo cua so 3D Gazebo")
    ap.add_argument("--ros-mode", choices=["demo", "mission"], default="mission")
    ap.add_argument("--inject", choices=["rc", "pin", ""], default="")
    args = ap.parse_args(argv)

    args.live = "live" in args.rest
    args.model = next((r for r in args.rest if r.endswith(".json")), None)
    if args.backend is None:
        args.backend = "gz" if args.test in GZ_ONLY else "sitl"
    if args.test in GZ_ONLY and args.backend != "gz":
        ap.error(f"{args.test} chi chay tren Gazebo")
    if args.live and args.test not in ("t11", "t12", "t13", "t15"):
        ap.error("che do live chi dung cho T1.1, T1.2, T1.3, T1.5")
    cap = re.compile(r"^\s*-?\d+(\.\d+)?\s+-?\d+(\.\d+)?\s*$")
    args.offsets = [tuple(float(x) for x in r.split()) for r in args.rest if cap.match(r)] or None

    if args.test == "ros2":
        out = new_run_dir("T3", args.backend)
    elif args.backend == "gz" and args.test not in GZ_ONLY:
        out = new_run_dir("T2", f"tang1_{args.test}")
    elif args.test in GZ_ONLY:
        out = new_run_dir("T2", TEN_BAI[args.test])
    else:
        out = new_run_dir("T1", TEN_BAI[args.test])

    gw = None

    def world_for(tai, lech=(0, 0), name=None):
        nonlocal gw
        gw = gw or _gen_world_module()
        if name is None:
            name = f"tai{tai:g}.sdf" if tuple(lech) == (0, 0) else f"lech_{lech[0]:g}_{lech[1]:g}.sdf"
        path = out / name
        path.write_text(gw.world_sdf(tai, tuple(lech)), encoding="utf-8")
        return path

    args.world_for = world_for
    print(f"== {args.test} ({args.backend}{', live' if args.live else ''}) -> {out}", flush=True)
    try:
        ok = TESTS[args.test](out, args)
    except KhongChay as e:
        print(str(e), flush=True)
        shutil.rmtree(out, ignore_errors=True)
        return 3
    except BaseException as e:  # noqa: BLE001
        traceback.print_exc()
        if not (out / "ket_qua.md").exists():
            shutil.rmtree(out, ignore_errors=True)
            print("Bai thu khong chay xong, khong co ket qua", flush=True)
        else:
            print(f"Bai bi ngat ({e}); ket qua dang do o {win_path(out)}", flush=True)
        return 2
    print((out / "ket_qua.md").read_text(encoding="utf-8"), flush=True)
    print(f"Tong ket: {'DAT' if ok else 'CO MUC KHONG DAT'}")
    print(f"Da luu vao: {win_path(out)}", flush=True)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
