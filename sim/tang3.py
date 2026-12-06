"""Tang 3: bay bang ROS 2 (ArduPilot DDS -> micro-ROS Agent -> 3 node drone_gd1).

Script nay giu cong 5760 cua SITL de lay log, theo doi va gay su co (INJECT_FS);
moi lenh bay di qua ROS 2 (/ap/...), khong qua MAVLink.
"""
import os
import re
import subprocess
import time
from pathlib import Path

from . import logread as L
from .common import ROOT, Sim, dat, kill_group, md_table, write_md
from .tang1 import phan_tich_mission, tieu_chi_mission, ve_mission

ROS_SETUP = os.environ.get("ROS_SETUP", "/opt/ros/jazzy/setup.bash")
WS_SETUP = os.environ.get("ROS_WS_SETUP", str(Path.home() / "ros2_ws" / "install" / "setup.bash"))
RUN_DIR = Path.home() / "ros2_run"


def _ros(cmd, log, env=None):
    full = f"source {ROS_SETUP} && source {WS_SETUP} && exec {cmd}"
    return subprocess.Popen(["bash", "-c", full], stdout=log, stderr=subprocess.STDOUT,
                            start_new_session=True, env=env)


def don_phien_cu():
    """Tat moi phien cu: node drone_gd1 mo coi, Agent, SITL, Gazebo."""
    for pat in ("drone_gd1", "micro_ros_agent", "ros2 launch drone_gd1", "arducopter", "gz sim"):
        subprocess.run(["pkill", "-f", pat], capture_output=True)
    time.sleep(3)
    for pat in ("drone_gd1", "micro_ros_agent", "arducopter", "gz sim"):
        subprocess.run(["pkill", "-9", "-f", pat], capture_output=True)


def t3(out, args):
    don_phien_cu()
    RUN_DIR.mkdir(exist_ok=True)
    agent = _ros("ros2 run micro_ros_agent micro_ros_agent udp4 -p 2019", open(RUN_DIR / "agent.out", "w"))
    launch = None
    gz_mode = args.backend == "gz"
    world = args.world_for(1.0, (0, 0), name="tarot_runway.sdf") if gz_mode else None
    inject = (args.inject or "").lower()
    if inject == "pin" and gz_mode:
        raise RuntimeError("INJECT_FS=pin chi dung voi vat ly SITL (Gazebo khong co pin)")
    rc = 1
    try:
        with Sim(out, "T3", backend=args.backend, world=world, gui=args.gui, instance=0, dds=True,
                 track=True) as sim:
            if args.ros_mode == "demo":
                cmd = "ros2 launch drone_gd1 demo.launch.py"
            else:
                cmd = (f"ros2 launch drone_gd1 mission.launch.py use_gazebo:={'true' if gz_mode else 'false'} "
                       f"out_dir:={out}")
            launch = _ros(f"timeout 600 {cmd}", open(out / "ros2_launch.log", "w"))
            print(f"  Da chay: {cmd}", flush=True)
            injected = False
            t0 = time.time()
            last_print = 0
            while launch.poll() is None:
                sim.sleep(0.5)
                if inject and not injected and sim.armed() and sim.dist_home() >= 100:
                    print(f"  INJECT_FS={inject} tai {sim.dist_home():.0f} m tu H", flush=True)
                    if inject == "rc":
                        sim.set_param("SIM_RC_FAIL", 1)
                    elif inject == "pin":
                        v = sim.last["SYS_STATUS"].voltage_battery / 1000
                        sim.set_param("BATT_LOW_VOLT", round(v + 0.5, 1))
                    injected = True
                if time.time() - last_print > 10:
                    print(f"  t={time.time() - t0:5.0f} s {sim.mode():7s} cach H {sim.dist_home():6.1f} m "
                          f"cao {sim.rel_alt():5.1f} m", flush=True)
                    last_print = time.time()
            rc = launch.returncode
            if sim.armed():
                print("  Node da thoat, cho drone ha canh...", flush=True)
                sim.wait_disarmed(300)
    finally:
        kill_group(launch)
        kill_group(agent)
        subprocess.run(["pkill", "-f", "drone_gd1"], capture_output=True)

    log_text = (out / "ros2_launch.log").read_text(errors="replace")
    states = re.findall(r"TRANG_THAI (\w+) t=([\d.]+)", log_text)
    if states:  # ma thoat cua 'ros2 launch' khong phan anh mission_node, lay theo trang thai cuoi
        rc = 0 if states[-1][0] == "XONG" else 1
    parts = [f"Backend vat ly: {args.backend}. Che do: {args.ros_mode}. INJECT_FS: {inject or 'khong'}. "
             f"Ma thoat cua node: {rc}."]
    if states:
        parts.append(md_table(["Trang thai mission_node", "Giay"], [[s, t] for s, t in states]))
    ok = rc == 0
    if args.ros_mode == "mission" and sim.bin:
        r = phan_tich_mission(sim.bin, has_battery=not gz_mode)
        rows, n_ok, n = tieu_chi_mission(r)
        ve_mission(r, out / "T3_mission_ros2.png", f"T3 Mission bang ROS 2 ({args.backend})")
        parts += ["### 7 tieu chi T1.5", md_table(["Tieu chi", "Do duoc", "Chuan", "Danh gia"], rows),
                  f"**{n_ok}/{n} tieu chi dat.** Trang thai cuoi: {states[-1][0] if states else '?'}",
                  "![T3](T3_mission_ros2.png)"]
        ok = ok and n_ok == n
        if inject:
            nhuong = any(s == "NHUONG_QUYEN" for s, _ in states)
            modes = L.mode_times(L.load(sim.bin, ["MODE"])["MODE"])
            parts.append(f"Su co {inject}: mission_node nhuong quyen: {dat(nhuong)}; che do FC: "
                         + " -> ".join(m for _, m in modes))
            ok = nhuong
    write_md(out / "ket_qua.md", "Tang 3: bay bang ROS 2", parts)
    return ok


TESTS = {"ros2": t3}

if __name__ == "__main__":
    print(ROOT)
