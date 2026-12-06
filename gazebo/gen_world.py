"""Sinh world Gazebo Harmonic cho Tarot 650 GD1.

    python3 gazebo/gen_world.py -o tarot_runway.sdf                 # tai 1 kg o tam
    python3 gazebo/gen_world.py --tai 0.5 -o tai0.5.sdf             # T2.1
    python3 gazebo/gen_world.py --lech 2 2 -o lech_2_2.sdf          # T2.2 (cm: truoc, phai)
    python3 gazebo/gen_world.py --tai 0 -o khong_tai.sdf            # drone 2,9 kg

Mo hinh vat ly (so lieu tu tab "Co so ly thuyet"):
  - Drone khong tai 2,9 kg (base_link 2,78 kg + 4 canh 0,03 kg); tai la model rieng noi bang
    DetachableJoint, thao bang topic /tarot650/payload/detach.
  - Truc co so 650 mm: tam motor cach tam khung 0,325 m (+/-0,2298 m theo x, y).
  - Canh 15 inch, moi canh 2 la, LiftDrag dat tai 0,7R = 0,133 m.
  - Luc day: ArduPilotPlugin doi PWM 1000-2000 ra toc do 0-838 rad/s. Dien tich la duoc chon
    de luc day toi da 1 dong co = 3,29 kgf (Bang 4.3, 25 V):
        2 la * 0.5 * rho * (0.133*838)^2 * A * cla * a0 = 3.29 * 9.81
    => A = 0,000845 m^2 (cla 4,25; a0 0,6). Luc day ti le binh phuong toc do (T ~ n^2, muc 3.4).
  - a0 = 0,6 rad (ban dau 0,3) hieu chinh theo du lieu canh that UIUC (sim/canh_quat.py): LiftDrag
    khong co van toc cam ung nen mat luc qua nhieu khi khi thoi doc truc qua dia (T1.3). Voi a0 0,3,
    T1.3 lech +9% o 20 do, +22% o 30 do; mo hinh khop UIUC du doan +2% va +10-13%. cda giam theo
    (0,10 -> 0,05) de he so can la canh khi treo (cda * a0) khong doi.
  - Gio va luc can than: WindEffects (luc ti le van toc gio tru van toc drone), he so 0,72: hieu chinh
    theo ket qua Gazebo cua nhom (tan goc nghieng ~ 0,039 x van toc tuong doi: 8,8 do o 4 m/s lang gio,
    11 do khi treo gio 5 m/s). Doc ghi 0,62 nhung voi world nay do duoc: 0,62 cho 6,5 do, 0,85 cho 12 do (o 4 m/s).
"""
import argparse
import math
from pathlib import Path

HOME_LAT = 10.7726003
HOME_LON = 106.6597995
D_NORTH = 250.0

ARM = 0.325 / math.sqrt(2)      # 0,2298 m
R_CP = 0.133                    # 0,7 R cua canh 15"
BLADE_AREA = 0.000845          # giu cla * a0 * A nhu ban a0 = 0,3, A = 0,00169
A0 = 0.6                       # rad, xem sim/canh_quat.py
CDA = 0.10 * 0.3 / A0          # giu cda * a0 khong doi
OMEGA_MAX = 838
Z0 = 0.28                       # do cao tam khung khi dung tren dat
M_BASE = 2.78
M_ROTOR = 0.03

# (ten, x, y, chieu quay: +1 CCW nhin tu tren xuong). Thu tu kenh ArduPilot Quad X.
ROTORS = [
    ("rotor_0", ARM, -ARM, +1),   # M1 truoc-phai CCW
    ("rotor_1", -ARM, ARM, +1),   # M2 sau-trai CCW
    ("rotor_2", ARM, ARM, -1),    # M3 truoc-trai CW
    ("rotor_3", -ARM, -ARM, -1),  # M4 sau-phai CW
]


def rotor_sdf(name, x, y, spin):
    return f"""
    <link name="{name}">
      <pose>{x:.4f} {y:.4f} 0.08 0 0 0</pose>
      <inertial>
        <mass>{M_ROTOR}</mass>
        <inertia><ixx>1e-5</ixx><iyy>3.6e-4</iyy><izz>3.6e-4</izz><ixy>0</ixy><ixz>0</ixz><iyz>0</iyz></inertia>
      </inertial>
      <visual name="disc">
        <geometry><cylinder><radius>0.1905</radius><length>0.004</length></cylinder></geometry>
        <material><ambient>{'0.1 0.1 0.1' if spin > 0 else '0.6 0.6 0.6'} 0.6</ambient>
                  <diffuse>{'0.1 0.1 0.1' if spin > 0 else '0.6 0.6 0.6'} 0.6</diffuse></material>
      </visual>
      <visual name="motor">
        <pose>0 0 -0.03 0 0 0</pose>
        <geometry><cylinder><radius>0.023</radius><length>0.035</length></cylinder></geometry>
      </visual>
    </link>
    <joint name="{name}_joint" type="revolute">
      <parent>base_link</parent>
      <child>{name}</child>
      <axis>
        <xyz>0 0 1</xyz>
        <limit><lower>-1e16</lower><upper>1e16</upper></limit>
        <dynamics><damping>0.004</damping></dynamics>
      </axis>
    </joint>"""


def liftdrag_sdf(name, spin):
    out = []
    for cp, fwd in ((R_CP, spin), (-R_CP, -spin)):
        out.append(f"""
    <plugin filename="gz-sim-lift-drag-system" name="gz::sim::systems::LiftDrag">
      <a0>{A0}</a0><alpha_stall>1.4</alpha_stall><cla>4.2500</cla><cda>{CDA:.3f}</cda><cma>0.0</cma>
      <cla_stall>-0.025</cla_stall><cda_stall>0.0</cda_stall><cma_stall>0.0</cma_stall>
      <area>{BLADE_AREA}</area><air_density>1.2041</air_density>
      <cp>{cp:.3f} 0 0</cp><forward>0 {fwd} 0</forward><upward>0 0 1</upward>
      <link_name>{name}</link_name>
    </plugin>""")
    return "".join(out)


def control_sdf(ch, name, spin):
    return f"""
      <control channel="{ch}">
        <jointName>{name}_joint</jointName>
        <useForce>1</useForce>
        <multiplier>{spin * OMEGA_MAX}</multiplier>
        <offset>0</offset>
        <servo_min>1000</servo_min>
        <servo_max>2000</servo_max>
        <type>VELOCITY</type>
        <p_gain>0.5</p_gain><i_gain>0</i_gain><d_gain>0</d_gain>
        <i_max>0</i_max><i_min>0</i_min>
        <cmd_max>3.0</cmd_max><cmd_min>-3.0</cmd_min>
        <controlVelocitySlowdownSim>1</controlVelocitySlowdownSim>
      </control>"""


def drone_sdf(co_tai):
    rotors = "".join(rotor_sdf(n, x, y, s) for n, x, y, s in ROTORS)
    lds = "".join(liftdrag_sdf(n, s) for n, _, _, s in ROTORS)
    ctrls = "".join(control_sdf(i, n, s) for i, (n, _, _, s) in enumerate(ROTORS))
    detach = """
    <plugin filename="gz-sim-detachable-joint-system" name="gz::sim::systems::DetachableJoint">
      <parent_link>base_link</parent_link>
      <child_model>payload</child_model>
      <child_link>link</child_link>
      <detach_topic>/tarot650/payload/detach</detach_topic>
    </plugin>""" if co_tai else ""
    arms = "".join(f"""
      <visual name="arm_{i}">
        <pose>{x / 2:.4f} {y / 2:.4f} 0.03 0 0 {math.atan2(y, x):.4f}</pose>
        <geometry><box><size>0.325 0.016 0.016</size></box></geometry>
        <material><ambient>0.05 0.05 0.05 1</ambient><diffuse>0.05 0.05 0.05 1</diffuse></material>
      </visual>""" for i, (_, x, y, _) in enumerate(ROTORS))
    return f"""
  <model name="tarot650">
    <pose>0 0 {Z0} 0 0 1.5708</pose>
    <link name="base_link">
      <enable_wind>true</enable_wind>
      <inertial>
        <mass>{M_BASE}</mass>
        <inertia><ixx>0.065</ixx><iyy>0.065</iyy><izz>0.115</izz><ixy>0</ixy><ixz>0</ixz><iyz>0</iyz></inertia>
      </inertial>
      <visual name="body">
        <geometry><box><size>0.20 0.14 0.07</size></box></geometry>
        <material><ambient>0.15 0.15 0.15 1</ambient><diffuse>0.15 0.15 0.15 1</diffuse></material>
      </visual>
      <visual name="nose">
        <pose>0.11 0 0.03 0 0 0</pose>
        <geometry><box><size>0.03 0.06 0.02</size></box></geometry>
        <material><ambient>1 0 0 1</ambient><diffuse>1 0 0 1</diffuse></material>
      </visual>{arms}
      <collision name="body_col">
        <geometry><box><size>0.20 0.14 0.07</size></box></geometry>
      </collision>
      <collision name="skid_l">
        <pose>0 0.12 -0.27 0 0 0</pose>
        <geometry><box><size>0.36 0.02 0.02</size></box></geometry>
      </collision>
      <collision name="skid_r">
        <pose>0 -0.12 -0.27 0 0 0</pose>
        <geometry><box><size>0.36 0.02 0.02</size></box></geometry>
      </collision>
      <visual name="skid_l_v">
        <pose>0 0.12 -0.27 0 0 0</pose>
        <geometry><box><size>0.36 0.02 0.02</size></box></geometry>
      </visual>
      <visual name="skid_r_v">
        <pose>0 -0.12 -0.27 0 0 0</pose>
        <geometry><box><size>0.36 0.02 0.02</size></box></geometry>
      </visual>
      <sensor name="imu_sensor" type="imu">
        <pose>0 0 0 3.141593 0 0</pose>
        <always_on>1</always_on>
        <update_rate>1000</update_rate>
      </sensor>
    </link>{rotors}{lds}{detach}
    <plugin name="ArduPilotPlugin" filename="ArduPilotPlugin">
      <fdm_addr>127.0.0.1</fdm_addr>
      <fdm_port_in>9002</fdm_port_in>
      <connectionTimeoutMaxCount>5</connectionTimeoutMaxCount>
      <lock_step>1</lock_step>
      <have_32_channels>0</have_32_channels>
      <modelXYZToAirplaneXForwardZDown degrees="true">0 0 0 180 0 0</modelXYZToAirplaneXForwardZDown>
      <gazeboXYZToNED degrees="true">0 0 0 180 0 90</gazeboXYZToNED>
      <imuName>imu_sensor</imuName>{ctrls}
    </plugin>
  </model>"""


def payload_sdf(mass, lech_truoc_cm, lech_phai_cm):
    # Drone quay mui ve Bac (+y Gazebo): truoc = +y, phai = +x
    x = lech_phai_cm / 100
    y = lech_truoc_cm / 100
    side = 0.12
    i = mass * (2 * side ** 2) / 12
    return f"""
  <model name="payload">
    <pose>{x:.3f} {y:.3f} {Z0 - 0.18:.3f} 0 0 0</pose>
    <link name="link">
      <inertial>
        <mass>{mass}</mass>
        <inertia><ixx>{i:.6f}</ixx><iyy>{i:.6f}</iyy><izz>{i:.6f}</izz><ixy>0</ixy><ixz>0</ixz><iyz>0</iyz></inertia>
      </inertial>
      <visual name="v">
        <geometry><box><size>{side} {side} 0.08</size></box></geometry>
        <material><ambient>0.9 0.75 0.1 1</ambient><diffuse>0.9 0.75 0.1 1</diffuse></material>
      </visual>
      <collision name="c">
        <geometry><box><size>{side} {side} 0.08</size></box></geometry>
      </collision>
    </link>
  </model>"""


def world_sdf(tai=1.0, lech=(0.0, 0.0), name="tarot_world"):
    co_tai = tai > 0
    return f"""<?xml version="1.0" ?>
<!-- Sinh boi gazebo/gen_world.py: tai {tai:g} kg, lech (truoc, phai) = {lech[0]:g}, {lech[1]:g} cm -->
<sdf version="1.9">
<world name="{name}">
  <physics name="1ms" type="ignore">
    <max_step_size>0.001</max_step_size>
    <real_time_factor>1.0</real_time_factor>
  </physics>
  <plugin filename="gz-sim-physics-system" name="gz::sim::systems::Physics"/>
  <plugin filename="gz-sim-sensors-system" name="gz::sim::systems::Sensors">
    <render_engine>ogre2</render_engine>
  </plugin>
  <plugin filename="gz-sim-user-commands-system" name="gz::sim::systems::UserCommands"/>
  <plugin filename="gz-sim-scene-broadcaster-system" name="gz::sim::systems::SceneBroadcaster"/>
  <plugin filename="gz-sim-imu-system" name="gz::sim::systems::Imu"/>
  <plugin filename="gz-sim-wind-effects-system" name="gz::sim::systems::WindEffects">
    <force_approximation_scaling_factor>0.72</force_approximation_scaling_factor>
    <horizontal>
      <magnitude><time_for_rise>2</time_for_rise></magnitude>
      <direction><time_for_rise>2</time_for_rise></direction>
    </horizontal>
    <vertical><noise type="gaussian"><mean>0</mean><stddev>0.0</stddev></noise></vertical>
  </plugin>
  <wind><linear_velocity>0 0 0</linear_velocity></wind>

  <spherical_coordinates>
    <latitude_deg>{HOME_LAT}</latitude_deg>
    <longitude_deg>{HOME_LON}</longitude_deg>
    <elevation>5</elevation>
    <heading_deg>0</heading_deg>
    <surface_model>EARTH_WGS84</surface_model>
  </spherical_coordinates>

  <scene>
    <ambient>0.8 0.8 0.8 1</ambient>
    <background>0.6 0.75 0.9 1</background>
    <sky></sky>
  </scene>
  <light type="directional" name="sun">
    <cast_shadows>true</cast_shadows>
    <pose>0 0 50 0 0 0</pose>
    <diffuse>0.9 0.9 0.9 1</diffuse>
    <specular>0.2 0.2 0.2 1</specular>
    <direction>-0.5 0.1 -0.9</direction>
  </light>

  <model name="ground_plane">
    <static>true</static>
    <link name="link">
      <collision name="c"><geometry><plane><normal>0 0 1</normal><size>1000 1000</size></plane></geometry></collision>
      <visual name="v"><geometry><plane><normal>0 0 1</normal><size>1000 1000</size></plane></geometry>
        <material><ambient>0.45 0.6 0.35 1</ambient><diffuse>0.45 0.6 0.35 1</diffuse></material></visual>
    </link>
  </model>
  <model name="runway">
    <static>true</static>
    <pose>0 {D_NORTH / 2:.1f} 0.005 0 0 0</pose>
    <link name="link">
      <visual name="v"><geometry><box><size>12 {D_NORTH + 40:.0f} 0.01</size></box></geometry>
        <material><ambient>0.3 0.3 0.3 1</ambient><diffuse>0.3 0.3 0.3 1</diffuse></material></visual>
    </link>
  </model>
  <model name="diem_H">
    <static>true</static>
    <pose>0 0 0.012 0 0 0</pose>
    <link name="link"><visual name="v"><geometry><cylinder><radius>1.5</radius><length>0.005</length></cylinder></geometry>
      <material><ambient>0.1 0.3 0.9 1</ambient><diffuse>0.1 0.3 0.9 1</diffuse></material></visual></link>
  </model>
  <model name="diem_D">
    <static>true</static>
    <pose>0 {D_NORTH:.1f} 0.012 0 0 0</pose>
    <link name="link"><visual name="v"><geometry><cylinder><radius>2</radius><length>0.005</length></cylinder></geometry>
      <material><ambient>1 0.5 0 1</ambient><diffuse>1 0.5 0 1</diffuse></material></visual></link>
  </model>
{drone_sdf(co_tai)}
{payload_sdf(tai, *lech) if co_tai else ''}
</world>
</sdf>
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tai", type=float, default=1.0, help="khoi luong tai (kg), 0 = khong tai")
    ap.add_argument("--lech", type=float, nargs=2, default=(0.0, 0.0), metavar=("TRUOC_CM", "PHAI_CM"))
    ap.add_argument("-o", "--out", required=True)
    a = ap.parse_args()
    Path(a.out).write_text(world_sdf(a.tai, tuple(a.lech)), encoding="utf-8")
    print(a.out)


if __name__ == "__main__":
    main()
