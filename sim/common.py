"""Ha tang chung cho cac bai mo phong Tarot 650 GD1.

- Khoi dong ArduPilot SITL (Tang 1: vat ly SITL; Tang 2: vat ly Gazebo qua JSON).
- Ket noi MAVLink, cac lenh bay co ban (GUIDED, Arm, Takeoff, toc do, tu the).
- Thu muc ket qua, bang Markdown, chuyen doi toa do.

Chay trong WSL Ubuntu, venv co pymavlink va matplotlib.
"""
import os

os.environ.setdefault("MAVLINK20", "1")

import csv
import datetime
import math
import shutil
import signal
import subprocess
import time
from pathlib import Path

from pymavlink import mavutil

ROOT = Path(__file__).resolve().parents[1]
PARAMS_DIR = ROOT / "params"
MODELS_DIR = ROOT / "models"
LOGS_DIR = ROOT / "logs"
LUA_DIR = ROOT / "scripts"
DOCS_DIR = ROOT / "docs"
ARDUPILOT = Path(os.environ.get("ARDUPILOT_HOME", str(Path.home() / "ardupilot")))
WORK_DIR = Path(os.environ.get("DRONE_WORK", str(Path.home() / "drone_sim_run")))

# Diem H: toa B1, DH Bach khoa CS1 (tab "Mo phong bay Drone SITL ROS2 Gazebo")
HOME_LAT = 10.7726003
HOME_LON = 106.6597995
HOME_ALT = float(os.environ.get("HOME_ALT", "5"))  # m AMSL, gia dinh; chi anh huong mat do khong khi
HOME_HDG = 0
D_NORTH = 250.0  # D cach H 250 m ve phia Bac

R_EARTH = 6378137.0

# Dong co: khop tarot650_base.param + sitl_test.param + model JSON
MOT_EXPO = 0.7
SPIN_MIN = 0.15
SPIN_MAX = 0.95
PWM_MIN = 1000
PWM_MAX = 2000

# pymavlink moi: mode_mapping_acm la {so: ten}; ban cu: {ten: so}
_acm = mavutil.mode_mapping_acm
MODE_NAME = dict(_acm) if all(isinstance(k, int) for k in _acm) else {v: k for k, v in _acm.items()}
MODE_ID = {v: k for k, v in MODE_NAME.items()}


# ---------------------------------------------------------------- toa do

def ne_from_latlon(lat, lon, lat0=HOME_LAT, lon0=HOME_LON):
    """(Bac, Dong) tinh bang m so voi diem goc."""
    n = math.radians(lat - lat0) * R_EARTH
    e = math.radians(lon - lon0) * R_EARTH * math.cos(math.radians(lat0))
    return n, e


def latlon_from_ne(n, e, lat0=HOME_LAT, lon0=HOME_LON):
    lat = lat0 + math.degrees(n / R_EARTH)
    lon = lon0 + math.degrees(e / (R_EARTH * math.cos(math.radians(lat0))))
    return lat, lon


# ---------------------------------------------------------------- dong co

def thrust_frac(pwm):
    """Ti le luc day (0..1) tu PWM theo duong cong ga cua ArduPilot (MOT_THST_EXPO)."""
    a = ((pwm - PWM_MIN) / (PWM_MAX - PWM_MIN) - SPIN_MIN) / (SPIN_MAX - SPIN_MIN)
    a = min(1.0, max(0.0, a))
    return (1 - MOT_EXPO) * a + MOT_EXPO * a * a


def thrust_frac_vatly(pwm, backend):
    """Ti le luc day that cua tung backend.
    SITL: model JSON dung cung duong cong expo voi ArduPilot.
    Gazebo: toc do canh ti le PWM, luc day LiftDrag ti le binh phuong toc do."""
    if backend == "gz":
        return max(0.0, (pwm - PWM_MIN) / (PWM_MAX - PWM_MIN)) ** 2
    return thrust_frac(pwm)


def pwm_from_thrust(t):
    """Nguoc lai cua thrust_frac: PWM du doan khi FC can ti le luc day t (pin day)."""
    e = MOT_EXPO
    a = (-(1 - e) + math.sqrt((1 - e) ** 2 + 4 * e * t)) / (2 * e)
    return PWM_MIN + (PWM_MAX - PWM_MIN) * (SPIN_MIN + (SPIN_MAX - SPIN_MIN) * a)


# ---------------------------------------------------------------- ket qua

def new_run_dir(kind, name):
    """kind: 'T1' -> logs/<name>_runs/<ts>; 'T2' -> logs/T2_runs/<ts>_<name>; 'T3' tuong tu."""
    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    if kind == "T1":
        d = LOGS_DIR / f"{name}_runs" / ts
    else:
        d = LOGS_DIR / f"{kind}_runs" / f"{ts}_{name}"
    d.mkdir(parents=True, exist_ok=True)
    return d


def md_table(headers, rows):
    out = ["| " + " | ".join(str(h) for h in headers) + " |",
           "|" + "|".join(":---:" for _ in headers) + "|"]
    for r in rows:
        out.append("| " + " | ".join(str(c) for c in r) + " |")
    return "\n".join(out)


def write_md(path, title, parts):
    text = f"# {title}\n\n_Tao luc {datetime.datetime.now():%d/%m/%Y %H:%M:%S}_\n\n"
    text += "\n\n".join(parts) + "\n"
    Path(path).write_text(text, encoding="utf-8")


def fmt(x, nd=2):
    if x is None:
        return "-"
    if isinstance(x, float) and math.isnan(x):
        return "nan"
    return f"{x:.{nd}f}"


def dat(ok):
    return "DAT" if ok else "**KHONG DAT**"


# ---------------------------------------------------------------- tien trinh

def port_listening(port):
    try:
        out = subprocess.run(["ss", "-ltnH", f"sport = :{port}"], capture_output=True, text=True).stdout
        return bool(out.strip())
    except FileNotFoundError:
        return False


def pgrep(pattern):
    r = subprocess.run(["pgrep", "-f", pattern], capture_output=True, text=True)
    return [int(p) for p in r.stdout.split()]


def kill_group(proc, wait=4.0):
    if proc is None or proc.poll() is not None:
        return
    try:
        os.killpg(proc.pid, signal.SIGTERM)
    except ProcessLookupError:
        return
    t0 = time.time()
    while time.time() - t0 < wait and proc.poll() is None:
        time.sleep(0.2)
    if proc.poll() is None:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass


class KhongChay(RuntimeError):
    """Bai tu choi chay vi dang co phien mo phong khac."""


# ---------------------------------------------------------------- SITL

class Sim:
    """Mot phien SITL (va Gazebo neu backend='gz') cho mot lan bay.

    Dung voi 'with':
        with Sim(out_dir, 'T1.1') as sim:
            sim.arm(); sim.takeoff(10) ...
    Khi thoat: tat mo phong, chep log .BIN ve out_dir/<name>.BIN, in SCRIPT_RC.
    """

    def __init__(self, out_dir, name, backend="sitl", model="tarot650_3.9kg.json",
                 world=None, gui=False, extra_params=None, instance=None, live=False,
                 dds=False, track=False, scripts=None):
        self.out_dir = Path(out_dir)
        self.name = name
        self.backend = backend
        self.model = model
        self.world = world
        self.gui = gui
        self.extra_params = dict(extra_params or {})
        self.live = live
        self.dds = dds
        self.scripts = list(scripts or [])   # file .lua chep vao workdir/scripts (SCR_ENABLE = 1)
        if instance is None:
            instance = 1 if backend == "sitl" else 0
        self.instance = instance
        self.port0 = 5760 + 10 * instance
        self.procs = []
        self.master = None
        self.last = {}
        self.statustext = []
        self.mode_changes = []  # (time.time(), mode)
        self.track_rows = [] if track else None
        self.t_start = None
        self.bin = None
        self.listeners = []

    # ---------------- khoi dong / tat
    def __enter__(self):
        try:
            self.start()
        except BaseException:
            # Khong de lai SITL/Gazebo mo coi giu cong khi khoi dong hong
            try:
                self.stop()
            except Exception:
                pass
            raise
        return self

    def __exit__(self, exc_type, exc, tb):
        try:
            self.stop()
        finally:
            print(f"SCRIPT_RC={0 if exc_type is None else 1}", flush=True)
        return False

    def _sitl_cmd(self, workdir):
        binary = ARDUPILOT / "build" / "sitl" / "bin" / "arducopter"
        if not binary.exists():
            raise RuntimeError(f"Khong thay {binary}. Build SITL truoc (tools/setup/install_sitl.sh).")
        defaults = [ARDUPILOT / "Tools" / "autotest" / "default_params" / "copter.parm",
                    PARAMS_DIR / "tarot650_base.param", PARAMS_DIR / "sitl_test.param"]
        if self.backend == "gz":
            defaults.append(PARAMS_DIR / "gz_tarot650.param")
            model_arg = "JSON"
        else:
            # SITL chi doc duoc duong dan tuong doi (tinh tu thu muc chay): chep model vao workdir
            shutil.copy(MODELS_DIR / self.model, workdir / self.model)
            model_arg = f"quad:{self.model}"
        if self.scripts:
            sdir = workdir / "scripts"
            sdir.mkdir(exist_ok=True)
            for f in self.scripts:
                shutil.copy(f, sdir / Path(f).name)
            self.extra_params.setdefault("SCR_ENABLE", 1)
        if self.dds:
            self.extra_params.setdefault("DDS_ENABLE", 1)
            self.extra_params.setdefault("DDS_UDP_PORT", 2019)
        # SITL doc lai file --defaults nhieu lan khi khoi dong; doc tu /mnt/c (o Windows) rat cham,
        # qua 60 s chua co HEARTBEAT. Chep vao workdir (o Linux) truoc.
        pdir = workdir / "params"
        pdir.mkdir(exist_ok=True)
        defaults = [Path(shutil.copy(p, pdir / p.name)) for p in defaults]
        if self.extra_params:
            extra = pdir / "extra.param"
            extra.write_text("".join(f"{k} {v}\n" for k, v in self.extra_params.items()))
            defaults.append(extra)
        home = f"{HOME_LAT},{HOME_LON},{HOME_ALT},{HOME_HDG}"
        return [str(binary), "--model", model_arg, "--speedup", "1", "--wipe",
                "--defaults", ",".join(str(p) for p in defaults),
                "--home", home, "-I", str(self.instance), "--sim-address=127.0.0.1"]

    def start(self):
        self.t_start = time.time()
        if self.live:
            if not port_listening(5762):
                raise KhongChay("SITL chua chay: chay .\\tools\\start_sitl.ps1 truoc, hoac bo chu live")
            self._connect(5762, timeout=10)
            self.pump(2)
            if self.armed():
                raise KhongChay("KHONG CHAY: drone dang Arm. Ha canh (LAND) roi chay lai")
            st = self.last.get("SYS_STATUS")
            if st is not None and 0 <= st.battery_remaining < 60:
                raise KhongChay(f"KHONG CHAY: pin con {st.battery_remaining}% (< 60%). "
                                "LAND, stop_sitl, start_sitl, Connect lai")
            return
        if port_listening(self.port0):
            raise KhongChay(f"KHONG CHAY: cong {self.port0} dang ban (dang co phien mo phong khac). "
                            "Tat bang .\\tools\\stop_sitl.ps1 hoac .\\tools\\stop_gz.ps1")
        if self.backend == "gz":
            if pgrep("gz sim") or port_listening(5760):
                raise KhongChay("KHONG CHAY: dang co phien mo phong khac (gz sim hoac cong 5760). "
                                "Ha canh neu dang bay, chay .\\tools\\stop_gz.ps1 roi chay lai bai")
            workdir = Path.home() / "gz_run"
            if workdir.exists():
                shutil.rmtree(workdir, ignore_errors=True)
        else:
            workdir = WORK_DIR / f"{datetime.datetime.now():%Y%m%d_%H%M%S}_{self.name}"
        workdir.mkdir(parents=True, exist_ok=True)
        self.workdir = workdir
        # Lua script tha tai
        if LUA_DIR.exists():
            shutil.copytree(LUA_DIR, workdir / "scripts", dirs_exist_ok=True)

        if self.backend == "gz":
            gz_log = open(workdir / "gz.out", "w")
            self.procs.append(subprocess.Popen(
                ["gz", "sim", "-s", "-r", "-v", "2", str(self.world)], cwd=workdir,
                stdout=gz_log, stderr=subprocess.STDOUT, start_new_session=True))
            if self.gui:
                self.procs.append(subprocess.Popen(
                    ["gz", "sim", "-g"], cwd=workdir, stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL, start_new_session=True))
            time.sleep(4)

        sitl_log = open(workdir / "sitl.out", "w")
        self.procs.append(subprocess.Popen(
            self._sitl_cmd(workdir), cwd=workdir, stdout=sitl_log,
            stderr=subprocess.STDOUT, start_new_session=True))
        self._connect(self.port0, timeout=60)
        if self.backend == "gz":
            from . import gz
            gz.set_wind(0)   # bat WindEffects voi gio 0 de co luc can than khi bay

    def _connect(self, port, timeout):
        t0 = time.time()
        last_err = None
        while time.time() - t0 < timeout:
            for p in self.procs:
                if p.poll() is not None:
                    raise RuntimeError(f"Mo phong da tat som (ma {p.returncode}). Xem {self.workdir}/sitl.out")
            try:
                self.master = mavutil.mavlink_connection(f"tcp:127.0.0.1:{port}", source_system=255,
                                                         retries=1)
                break
            except Exception as e:  # SITL chua mo cong
                last_err = e
                time.sleep(1)
        if self.master is None:
            raise RuntimeError(f"Khong noi duoc cong {port}: {last_err}")
        if self.master.wait_heartbeat(timeout=60) is None:
            raise RuntimeError("Khong nhan duoc HEARTBEAT tu SITL")
        self.target = (self.master.target_system, self.master.target_component)
        self.master.mav.request_data_stream_send(self.target[0], self.target[1],
                                                 mavutil.mavlink.MAV_DATA_STREAM_ALL, 10, 1)
        # cho co vi tri (home) truoc khi lam gi khac
        self.wait(lambda: self._gpi() is not None and self._gpi().lat != 0, 120, "GPS/EKF san sang")

    def download_last_log(self, path, timeout=300):
        """Tai log .BIN moi nhat qua MAVLink (dung cho che do live)."""
        m, (ts, tc) = self.master, self.target
        m.mav.log_request_list_send(ts, tc, 0, 0xFFFF)
        entries = {}
        t0 = time.time()
        while time.time() - t0 < 5:
            e = m.recv_match(type="LOG_ENTRY", blocking=True, timeout=0.5)
            if e is not None and e.size > 0:
                entries[e.id] = e.size
                if e.id == e.last_log_num and len(entries) >= e.num_logs:
                    break
        if not entries:
            return None
        log_id = max(entries)
        size = entries[log_id]
        buf = bytearray(size)
        have = set()
        nchunk = (size + 89) // 90
        print(f"  Tai log {log_id} ({size / 1e6:.1f} MB) qua MAVLink...", flush=True)
        m.mav.log_request_data_send(ts, tc, log_id, 0, size)
        t0 = time.time()
        while len(have) < nchunk and time.time() - t0 < timeout:
            d = m.recv_match(type="LOG_DATA", blocking=True, timeout=1.0)
            if d is None:
                missing = next(i for i in range(nchunk) if i not in have)
                m.mav.log_request_data_send(ts, tc, log_id, missing * 90, size - missing * 90)
                continue
            if d.id != log_id or d.count == 0:
                continue
            buf[d.ofs:d.ofs + d.count] = bytes(d.data[:d.count])
            have.add(d.ofs // 90)
        m.mav.log_request_end_send(ts, tc)
        Path(path).write_bytes(bytes(buf))
        return Path(path)

    def stop(self):
        if self.live and self.master is not None:
            self.out_dir.mkdir(parents=True, exist_ok=True)
            try:
                self.bin = self.download_last_log(self.out_dir / f"{self.name}.BIN")
            except Exception as e:
                print(f"  Khong tai duoc log: {e}", flush=True)
            if self.track_rows:
                with open(self.out_dir / f"{self.name}_track.csv", "w", newline="") as f:
                    w = csv.DictWriter(f, fieldnames=list(self.track_rows[0].keys()))
                    w.writeheader()
                    w.writerows(self.track_rows)
        if self.master is not None:
            try:
                self.master.close()
            except Exception:
                pass
        for p in reversed(self.procs):
            kill_group(p)
        self.procs = []
        if self.live or not hasattr(self, "workdir"):
            return
        self.out_dir.mkdir(parents=True, exist_ok=True)
        bins = sorted((self.workdir / "logs").glob("*.BIN"), key=lambda p: p.stat().st_mtime)
        if bins:
            self.bin = self.out_dir / f"{self.name}.BIN"
            shutil.copy2(bins[-1], self.bin)
        sitl_out = self.workdir / "sitl.out"
        if sitl_out.exists():
            shutil.copy2(sitl_out, self.out_dir / f"{self.name}_sitl.out")
        if self.track_rows:
            with open(self.out_dir / f"{self.name}_track.csv", "w", newline="") as f:
                w = csv.DictWriter(f, fieldnames=list(self.track_rows[0].keys()))
                w.writeheader()
                w.writerows(self.track_rows)
        if self.backend == "sitl":
            shutil.rmtree(self.workdir, ignore_errors=True)

    # ---------------- nhan ban tin
    def pump(self, duration=0.0):
        end = time.time() + duration
        while True:
            m = self.master.recv_match(blocking=True, timeout=0.05)
            if m is not None:
                self._handle(m)
            if time.time() >= end and m is None:
                return
            if time.time() >= end + 0.5:
                return

    def _handle(self, m):
        t = m.get_type()
        if t == "BAD_DATA":
            return
        if t == "HEARTBEAT":
            if m.type == mavutil.mavlink.MAV_TYPE_GCS or m.autopilot == mavutil.mavlink.MAV_AUTOPILOT_INVALID:
                return
            old = self.last.get("HEARTBEAT")
            if old is None or old.custom_mode != m.custom_mode:
                self.mode_changes.append((time.time(), MODE_NAME.get(m.custom_mode, str(m.custom_mode))))
        elif t == "STATUSTEXT":
            self.statustext.append((time.time(), m.text))
            print(f"    [FC] {m.text}", flush=True)
        self.last[t] = m
        if t == "GLOBAL_POSITION_INT" and self.track_rows is not None and m.lat != 0:
            n, e = ne_from_latlon(m.lat * 1e-7, m.lon * 1e-7)
            self.track_rows.append({
                "t": round(time.time() - self.t_start, 2), "x_dong": round(e, 2), "y_bac": round(n, 2),
                "alt": round(m.relative_alt / 1000, 2), "spd": round(math.hypot(m.vx, m.vy) / 100, 2),
                "mode": self.mode()})
        for cb in self.listeners:
            cb(m)

    def sleep(self, s):
        self.pump(s)

    def wait(self, cond, timeout, what, every=None):
        t0 = time.time()
        last_cb = 0
        while True:
            self.pump(0.1)
            if cond():
                return time.time() - t0
            if every is not None and time.time() - last_cb > every[0]:
                every[1]()
                last_cb = time.time()
            if time.time() - t0 > timeout:
                raise TimeoutError(f"Qua {timeout} s ma chua: {what}")

    # ---------------- trang thai
    def _gpi(self):
        return self.last.get("GLOBAL_POSITION_INT")

    def rel_alt(self):
        g = self._gpi()
        return g.relative_alt / 1000 if g else 0.0

    def ne(self):
        g = self._gpi()
        return ne_from_latlon(g.lat * 1e-7, g.lon * 1e-7)

    def dist_home(self):
        n, e = self.ne()
        return math.hypot(n, e)

    def ground_speed(self):
        g = self._gpi()
        return math.hypot(g.vx, g.vy) / 100 if g else 0.0

    def boot_s(self):
        g = self._gpi()
        return g.time_boot_ms / 1000 if g else 0.0

    def mode(self):
        hb = self.last.get("HEARTBEAT")
        return MODE_NAME.get(hb.custom_mode, str(hb.custom_mode)) if hb else "?"

    def armed(self):
        hb = self.last.get("HEARTBEAT")
        return bool(hb and hb.base_mode & mavutil.mavlink.MAV_MODE_FLAG_SAFETY_ARMED)

    # ---------------- tham so
    def set_param(self, name, value, timeout=5):
        for _ in range(3):
            self.master.mav.param_set_send(self.target[0], self.target[1], name.encode(), float(value),
                                           mavutil.mavlink.MAV_PARAM_TYPE_REAL32)
            t0 = time.time()
            while time.time() - t0 < timeout / 3:
                m = self.master.recv_match(type="PARAM_VALUE", blocking=True, timeout=0.2)
                if m is not None:
                    self._handle(m)
                    if m.param_id == name and abs(m.param_value - float(value)) < 1e-3 * max(1, abs(value)):
                        return True
                self.pump(0)
        raise RuntimeError(f"Khong dat duoc tham so {name}={value}")

    def get_param(self, name, timeout=5):
        self.master.mav.param_request_read_send(self.target[0], self.target[1], name.encode(), -1)
        t0 = time.time()
        while time.time() - t0 < timeout:
            m = self.master.recv_match(type="PARAM_VALUE", blocking=True, timeout=0.2)
            if m is not None:
                self._handle(m)
                if m.param_id == name:
                    return m.param_value
        raise RuntimeError(f"Khong doc duoc tham so {name}")

    # ---------------- lenh
    def command(self, cmd, p1=0, p2=0, p3=0, p4=0, p5=0, p6=0, p7=0):
        self.master.mav.command_long_send(self.target[0], self.target[1], cmd, 0, p1, p2, p3, p4, p5, p6, p7)

    def set_mode(self, name, timeout=15):
        mid = MODE_ID[name]
        self.wait(lambda: self.mode() == name, timeout, f"vao che do {name}",
                  every=(1.0, lambda: self.master.set_mode(mid)))

    def arm(self, timeout=180):
        def try_arm():
            self.command(mavutil.mavlink.MAV_CMD_COMPONENT_ARM_DISARM, 1)
        try:
            self.wait(self.armed, timeout, "Arm", every=(3.0, try_arm))
        except TimeoutError:
            prearm = [t for _, t in self.statustext if "PreArm" in t or "Arm" in t][-3:]
            raise RuntimeError("Khong arm duoc: " + "; ".join(prearm))

    def takeoff(self, alt, timeout=90):
        self.command(mavutil.mavlink.MAV_CMD_NAV_TAKEOFF, p7=alt)
        self.wait(lambda: self.rel_alt() >= alt - 0.3, timeout, f"len {alt} m")

    def goto(self, n, e, alt):
        lat, lon = latlon_from_ne(n, e)
        mask = 0b110111111000  # chi dung vi tri
        self.master.mav.set_position_target_global_int_send(
            0, self.target[0], self.target[1], mavutil.mavlink.MAV_FRAME_GLOBAL_RELATIVE_ALT_INT, mask,
            int(lat * 1e7), int(lon * 1e7), alt, 0, 0, 0, 0, 0, 0, 0, 0)

    def goto_wait(self, n, e, alt, tol=1.0, timeout=180):
        def arrived():
            cn, ce = self.ne()
            return math.hypot(cn - n, ce - e) < tol and abs(self.rel_alt() - alt) < 0.5
        # Gui mot lan: dich vi tri trong GUIDED khong het han. Gui lai lien tuc lam WPNav (GUID_OPTIONS 64)
        # tinh lai doan bay tu dau, drone khong bao gio tang toc toi WPNAV_SPEED.
        self.goto(n, e, alt)
        self.wait(arrived, timeout, f"toi ({n:.0f}, {e:.0f}, {alt:.0f})")

    def vel(self, vx, vy, vz, yaw_rate=None, body=False):
        """Toc do (m/s). body=True: vx tien, vy phai; nguoc lai: Bac, Dong. vz duong la xuong."""
        # Luon gui yaw_rate (0 neu khong xoay): neu bo qua yaw, Copter tu quay mui theo huong bay
        mask = 0b0000010111000111
        frame = mavutil.mavlink.MAV_FRAME_BODY_OFFSET_NED if body else mavutil.mavlink.MAV_FRAME_LOCAL_NED
        self.master.mav.set_position_target_local_ned_send(
            0, self.target[0], self.target[1], frame, mask, 0, 0, 0, vx, vy, vz, 0, 0, 0, 0,
            yaw_rate or 0)

    def att(self, roll_deg, pitch_deg, yaw_deg, climb=0.5):
        """Lenh tu the trong GUIDED. climb=0.5 nghia la giu do cao (GUID_OPTIONS bit 3 = 0)."""
        q = euler_to_quat(math.radians(roll_deg), math.radians(pitch_deg), math.radians(yaw_deg))
        self.master.mav.set_attitude_target_send(0, self.target[0], self.target[1], 0b00000111, q,
                                                 0, 0, 0, climb)

    def wait_disarmed(self, timeout=300):
        self.wait(lambda: not self.armed(), timeout, "ha canh va disarm")

    def land_wait(self, timeout=180):
        self.set_mode("LAND")
        self.wait_disarmed(timeout)

    def hover_until(self, seconds):
        self.pump(seconds)


def euler_to_quat(r, p, y):
    cr, sr = math.cos(r / 2), math.sin(r / 2)
    cp, sp = math.cos(p / 2), math.sin(p / 2)
    cy, sy = math.cos(y / 2), math.sin(y / 2)
    return [cr * cp * cy + sr * sp * sy,
            sr * cp * cy - cr * sp * sy,
            cr * sp * cy + sr * cp * sy,
            cr * cp * sy - sr * sp * cy]


def bay_len(sim, alt):
    """GUIDED -> Arm -> cat canh toi alt (m)."""
    sim.set_mode("GUIDED")
    sim.arm()
    sim.takeoff(alt)
