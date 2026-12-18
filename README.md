# Mô phỏng drone Tarot 650 tải 1 kg (GĐ1)

Code mô phỏng cho đồ án Drone HK261: quadcopter Tarot Iron Man 650, 4 × SunnySky X4112S KV400, cánh 15×5,5, pin 6S 6000 mAh, Pixhawk 6C Mini chạy ArduCopter, MTOW thiết kế 3,9 kg (tải tối đa 1 kg).

Mô phỏng có ba tầng, mỗi tầng kiểm chứng một phần của hệ thống:

| Tầng | Thành phần | Kiểm chứng gì |
|:---|:---|:---|
| 1 | ArduPilot SITL, model `models/tarot650_*.json` | Tham số `tarot650_base.param`, ga treo, PWM, failsafe, gió, mission, băng thông MAVLink |
| 2 | Gazebo Harmonic + `ardupilot_gazebo` (SITL `--model JSON`) | Kiểm chéo Tầng 1 trên vật lý khác; tải lệch tâm; khối tải 1 kg rơi thật |
| 3 | ROS 2 Jazzy, ArduPilot DDS, micro-ROS Agent, package `drone_gd1` | Mission chạy hoàn toàn qua ROS 2 bằng 3 node; nhường quyền khi failsafe |

Ký hiệu bài trong mã là T1.x, T2.x như trong Google Doc của nhóm (trong báo cáo đổi thành MP1.x, MP2.x để không trùng bài bay thật T0–T8).

## Cấu trúc thư mục

```
params/          tarot650_base.param (bộ tham số của nhóm), sitl_test.param, gz_tarot650.param
models/          model SITL theo tải 0 / 0,25 / 0,5 / 0,75 / 1 kg + gen_models.py (cách tính)
gazebo/          gen_world.py: sinh world Gazebo (drone, tải tháo rời, H, D vòng tròn cam)
scripts/         Lua chạy trên FC (SCR_ENABLE = 1): tha_tai.lua (tự thả ở waypoint rồi RTL; thả tay mặc định tắt),
                 canh_bao.lua (ga treo > 0,6, pin theo áp có tải)
sim/             mã Python chạy bài và phân tích log (.BIN)
  common.py        khởi động SITL/Gazebo, lệnh MAVLink
  tang1.py         T1.1–T1.8      tang2.py   T2.2, T2.3      tang3.py   ROS 2
  tang_lua.py      kiểm thử script Lua trên SITL    canh_quat.py   hiệu chỉnh cánh quạt Gazebo (UIUC)
  ly_thuyet.py     đối chiếu lý thuyết (không cần SITL)
  mp_relay.py      trạm chuyển tiếp Mission Planner, cổng 5780
ros2_ws/src/drone_gd1/   package ROS 2: mission_node, payload_node, monitor_node, demo_node
tools/           lệnh PowerShell (Windows) và bash (WSL); tools/setup/ để cài môi trường
docs/            T1.5_mission.waypoints, lua_mission.waypoints, canh_quat/ (dữ liệu UIUC), HuongDan_Bay_SITL_MissionPlanner.md
logs/            kết quả từng lần chạy (không đưa vào git)
```

## Cài đặt (một lần, trong WSL Ubuntu 24.04)

Bước 0, trên Windows (PowerShell **Run as administrator**). Máy cần bật ảo hoá trong BIOS; RAM 16 GB là đủ cho cả ba tầng.

```powershell
wsl --install --no-distribution --web-download   # Windows 10 chưa có WSL: cài nền WSL trước, rồi Restart máy
wsl --install -d Ubuntu-24.04                    # sau khi khởi động lại; Ubuntu hỏi username và mật khẩu
```

- Trên Windows 10 chưa cập nhật WSL, `wsl --install -d Ubuntu-24.04` chạy ngay sẽ báo `Invalid distribution name`; chạy dòng đầu, khởi động lại máy, rồi mới chạy dòng thứ hai.
- Khởi động lại bằng **Start → Power → Restart**. Chọn Shut down rồi bật lại thì Windows 10 (Fast Startup) chưa nạp WSL, lệnh `wsl` báo `WSL_E_WSL_OPTIONAL_COMPONENT_REQUIRED`.
- Máy 16 GB RAM nên giới hạn WSL bằng file `%UserProfile%\.wslconfig` rồi chạy `wsl --shutdown`:

  ```ini
  [wsl2]
  memory=8GB
  swap=8GB
  ```

  Chạy từng script cài và từng bài một; chạy song song (ví dụ biên dịch Gazebo trong lúc SITL đang bay) dễ hết RAM.

Sau đó, trong Ubuntu, tại thư mục dự án (`cd /mnt/c/<đường dẫn tới thư mục dự án>`):

```bash
bash tools/setup/install_sitl.sh        # Tầng 1: ArduPilot SITL (Copter-4.7.2) + ~/venv-ardupilot (pymavlink, matplotlib)
bash tools/setup/install_gazebo.sh      # Tầng 2: Gazebo Harmonic + ardupilot_gazebo
bash tools/setup/install_ros2.sh        # Tầng 3: ROS 2 Jazzy, micro-ROS Agent, SITL build lại với DDS
bash tools/setup/build_drone_gd1.sh     # package drone_gd1
```

ArduPilot được ghim ở bản ổn định **`Copter-4.7.2`** (commit `fb773567`, đổi bằng biến `AP_TAG`). Từ 4.7 nhiều tham số đổi tên và đổi đơn vị sang m, m/s (`WPNAV_SPEED` 400 cm/s → `WP_SPD` 4 m/s, `RTL_ALT` 2500 cm → `RTL_ALT_M` 25 m, `SRn_*` → `MAV(n+1)_*`), và tên cũ bị bỏ qua mà không báo lỗi; `params/*.param` đã dùng tên mới. Micro-XRCE-DDS-Gen ghim ở v4.7.1 cho khớp bản 4.7.2 (bản 4.6 cần v4.5.1: đặt `DDSGEN_TAG=v4.5.1`).

Máy đã cài bản 4.6.3 thì nâng cấp bằng các lệnh sau (trong Ubuntu, tại thư mục dự án; khoảng 30–40 phút):

```bash
bash tools/setup/install_sitl.sh      # checkout Copter-4.7.2, build lại SITL
bash tools/setup/install_ros2.sh      # DDS-Gen v4.7.1, ardupilot_msgs, build lại SITL có DDS
bash tools/setup/build_drone_gd1.sh   # build lại package drone_gd1
```

Số chuẩn trong các bảng dưới đây đo trên 4.6.3 (06–07/12/2026). Chạy lại toàn bộ trên 4.7.2 ngày 17/12/2026 (máy mới, cài từ đầu theo mục này): mọi bài đều đạt, số lệch nhỏ so với 4.6.3, ví dụ T1.1 MOT_THST_HOVER 0,306 và PWM treo 1536 µs; T1.4 0,227 (0 kg) → 0,306 (1 kg); T1.5 3,65 phút, pin còn 81%; T2.1 1549 / 1473 µs; mission ROS 2 7/7 (SITL) và 6/6 (Gazebo).

Script PowerShell tự tìm thư mục dự án (không cần đường dẫn cố định) và tự chọn bản Ubuntu đã cài trong WSL (`Ubuntu-24.04`, rồi `Ubuntu`); chỉ định bản khác bằng biến `DRONE_WSL_DISTRO`. Nếu PowerShell chặn script: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.

## Chạy

Mỗi bài là một lệnh PowerShell trong thư mục dự án. Lệnh tự mở mô phỏng, bay, lấy log, phân tích, vẽ hình rồi tắt mô phỏng. Kết quả nằm trong thư mục mới `logs\...\<ngày_giờ>\`, file chính là `ket_qua.md`. Mỗi lần bay in `SCRIPT_RC=0` nếu không lỗi; cả bài xong khi in `Da luu vao: ...`.

| Bài | Lệnh | Kết quả chuẩn của nhóm (để so) |
|:---|:---|:---|
| T1.1 Treo 10 m | `.\tools\run_t11.ps1` | MOT_THST_HOVER ≈ 0,30; PWM treo ≈ 1528 µs |
| T1.2 PWM theo động tác | `.\tools\run_t12.ps1` | Dấu 4 hiệu số PWM đúng |
| T1.3 Nghiêng 1/cosθ | `.\tools\run_t13.ps1` | Lực đẩy lệch 1/cosθ dưới vài % |
| T1.4 Treo theo tải | `.\tools\run_t14.ps1` | MOT_THST_HOVER 0,224 (0 kg) → 0,299 (1 kg) |
| T1.5 Mission chuẩn | `.\tools\run_t15.ps1` | 7/7 tiêu chí, 3,7 phút, pin còn 81% |
| T1.6 Failsafe | `.\tools\run_t16.ps1` | 6/6 phản ứng đúng; fence thành tường ở 58 m |
| T1.7 Gió | `.\tools\run_t17.ps1` | Gió 5 m/s nghiêng ≈ 11°; ngược gió 7 m/s chạm 30° |
| T1.8 Băng thông MAVLink | `.\tools\run_t18.ps1` | Mặc định dùng ≈ 43% radio 57600 |
| Lua script (mục 7.2) | `.\tools\run_lua.ps1` | Script tự thả ở D, tự RTL sau 3 s, cảnh báo ga treo và pin; mission đạt 7/7 |
| T2.1 Treo trên Gazebo | `.\tools\run_gz_tang1.ps1 t14` | PWM treo 1536 µs (1 kg), 1462 µs (0 kg) |
| T2.2 Tải lệch tâm | `.\tools\run_t22.ps1` | Lệch chéo 2 cm: M1 +12 µs, M2 −12 µs |
| T2.3 Thả tải thật | `.\tools\run_t23.ps1` | Độ cao nhích ≈ +9 cm lúc thả; RTL đạt |
| Kiểm chéo T1.2, T1.3, T1.7 | `.\tools\run_gz_tang1.ps1 t12 t13 t17` | Bảng so sánh trong `ket_qua.md` |
| Demo ROS 2 | `.\tools\run_ros2_demo.ps1 [-Gazebo] [-Gui]` | Cất cánh 10 m, treo, hạ cánh qua ROS 2 |
| Mission ROS 2 | `.\tools\run_ros2_mission.ps1 [-Gazebo] [-Gui]` | 7/7 tiêu chí T1.5, trạng thái cuối XONG |
| ROS 2 + failsafe | `.\tools\run_ros2_mission.ps1 -Su_co rc` (hoặc `pin`) | mission_node NHUONG_QUYEN, drone tự RTL |

Bài Tầng 1 có hai cách chạy: mặc định mở SITL riêng ở cổng 5770; thêm `live` (chỉ T1.1, T1.2, T1.3, T1.5) để bay trên SITL đang nối Mission Planner (mở trước bằng `.\tools\start_sitl.ps1`). Đổi model: `.\tools\run_t11.ps1 "" tarot650_2.9kg.json`.

Bay tay: `.\tools\start_sitl.ps1` (SITL) hoặc `.\tools\start_gz.ps1 [-KhongTai]` (Gazebo), rồi Mission Planner nối TCP 127.0.0.1 cổng 5760. Xong thì `.\tools\stop_sitl.ps1` hoặc `.\tools\stop_gz.ps1`. Chi tiết trong `docs/HuongDan_Bay_SITL_MissionPlanner.md`.

Xem bài tự động trên Mission Planner: `.\tools\mp_relay.ps1` một lần đầu buổi, chạy bài, rồi trong 30 giây nối TCP 127.0.0.1 cổng **5780** và để nguyên kết nối. Chỉ xem, không bấm Arm, đổi mode hay Fly To Here. Cuối buổi: `.\tools\mp_relay.ps1 -Tat`.

### Cổng

| Cổng | Dùng cho |
|:---|:---|
| 5760 / 5762 / 5763 | SITL bay tay, Gazebo, Tầng 3 (SERIAL0 / SERIAL1 / SERIAL2). Tầng 3: script giữ 5760, trạm mp_relay dùng 5762, payload_node dùng 5763 |
| 5770 / 5772 / 5773 | SITL riêng của bài Tầng 1. T1.8 đo trên 5773 |
| 5780 | Trạm chuyển tiếp cho Mission Planner (tự đổi giữa 5762 và 5772) |
| 9002 (UDP) | Gazebo ↔ SITL (JSON) |
| 2019 (UDP) | ArduPilot DDS ↔ micro-ROS Agent |

Chỉ chạy một bài một lúc. Khi bài đang chạy, đừng gọi `start_*`, `stop_*`, `run_ros2_*`: các lệnh này tắt mọi SITL đang chạy.

## Căn cứ của mô hình

Mọi số đầu vào lấy từ Google Doc của nhóm (tab "Cơ sở lý thuyết vật lý để chọn linh kiện" và "Thông số nhiệm vụ bay"):

- Lực đẩy tối đa một động cơ 3,29 kgf ở pin đầy (bảng thử X4112S KV400, cánh 15×5,5, 25 V). Ga treo lý thuyết `MOT_THST_HOVER = m / (4 × 3,29)`: 0,220 (2,9 kg) đến 0,296 (3,9 kg). Model SITL dùng đúng giá trị này cho `hoverThrOut`.
- PWM treo dự đoán từ đường cong ga ArduPilot (`MOT_THST_EXPO = 0,7`, spin 0,15–0,95): 1527 µs ở 3,9 kg. Trên Gazebo, lực đẩy LiftDrag tỉ lệ bình phương tốc độ cánh, nên dự đoán là 1544 µs ở 3,9 kg và 1469 µs ở 2,9 kg. Chạy `.\tools\ly_thuyet.ps1` (hoặc `python3 -m sim.ly_thuyet` trong WSL) để in bảng đối chiếu. Đang bay tay trong Gazebo, thả tải bằng `.\tools\gz_detach.ps1`.
- Công suất treo 445 W / 20 A ở 3,9 kg, tỉ lệ m^1,5 (285 W ở 2,9 kg), dùng cho `refCurrent` của từng model.
- Lực cản (`refSpd`, `refAngle`) hiệu chỉnh theo kết quả T1.7 của nhóm (lặng gió bay 4 m/s nghiêng 8,5°), tính cả lực cản thân (∝ v²) và lực cản động lượng cánh quạt (`mdrag_coef`) như SITL mô phỏng: `refAngle = 36,2°`. Điện trở trong pin `refBatRes = 0,01 Ω` là giả định, chưa đo.
- Mômen quán tính cố định `[0,103; 0,103; 0,206] kg·m²` cho mọi mức tải (giá trị SITL tự tính cho 3,9 kg; giả định, chưa đo). Để SITL tự tính theo khối lượng thì drone nhẹ bị dao động (PWM nhảy 1150–1725 µs), vì lực đẩy tối đa không đổi mà quán tính giảm; tải 1 kg treo dưới tâm gần như không thêm quán tính.
- Gazebo: diện tích lá cánh chọn để lực đẩy tối đa bằng 3,29 kgf ở 838 rad/s; gió và lực cản thân bằng WindEffects hệ số 0,72 (luôn bật, kể cả lặng gió), hiệu chỉnh theo kết quả Gazebo của nhóm: lặng gió 4 m/s nghiêng 8,8°, treo gió 5 m/s nghiêng 11°. Doc ghi 0,62 nhưng với world này đo được 0,62 cho 6,5°, 0,85 cho 12°; nội suy ra 0,72.
- Fence 300 m và RTL 25 m chỉ là cấu hình mô phỏng; bay thử thật dùng bảng failsafe trong báo cáo.

## Lưu ý khi đọc kết quả

- Có `ket_qua.md` chưa chắc bài chạy được: phải thấy `SCRIPT_RC=0` ở mọi lần bay và mỗi lần bay có file `.BIN`.
- T1.3: lực đẩy đo thấp hơn 1/cosθ vài % khi bay nhanh, vì lực cản thân của SITL tính theo cả trục Z thân và đỡ một phần trọng lượng. Ngưỡng đạt là 5% (doc ghi "dưới vài %").
- T1.3 trên Gazebo: lực đẩy đo cao hơn 1/cosθ khi bay nhanh, vì khi chúi mũi bay tới, khí thổi dọc trục qua đĩa cánh làm góc tấn lá cánh giảm. LiftDrag không có vận tốc cảm ứng nên với `a0 = 0,3` mất lực quá mức (+9% ở 20°, +22% ở 30°). `sim/canh_quat.py` khớp mô hình cánh (phần tử cánh + động lượng, vận tốc cảm ứng Glauert) với dữ liệu UIUC của APC 14×7 và 16×8 (`docs/canh_quat/`; UIUC không có 15×5,5, quy đổi theo P/D), dự đoán cho cánh 15×5,5: ≈0% ở 10°, +2% ở 20°, +9 đến +15% ở 30°. World dùng `a0 = 0,6` (diện tích lá và `cda` bù lại để lực đẩy và lực cản lá khi treo không đổi). Tiêu chí Gazebo: lệch dưới 5% đến 20°, ở 30° lệch dương và dưới 15% (chuẩn Gazebo của nhóm: +6%).
- Cửa sổ 3D Gazebo làm mô phỏng chậm. Lấy số liệu báo cáo thì chạy không cửa sổ.
- Gazebo không mô phỏng pin: dòng, công suất bằng 0, pin luôn 100%.
- `MOT_THST_HOVER` là giá trị ArduPilot tự học, thay đổi chậm; trong telemetry Tầng 3 nó có thể chưa phản ánh tải khi đang chở, nên cảnh báo ga treo của monitor_node chỉ mang tính tham khảo. Muốn biết ga treo có tải thì dùng T1.1 hoặc T2.1.
- Topic `/ap/status` (`ardupilot_msgs/Status`) có từ ArduPilot 4.7, nên bản 4.7.2 đang ghim có sẵn. `payload_node` vẫn đọc HEARTBEAT trên kết nối MAVLink 5763 (chỉ đọc) và phát chế độ, trạng thái Arm lên `/drone_gd1/ap_status` làm nguồn dự phòng cho firmware 4.6; các node nghe cả hai. Mọi lệnh bay đi qua ROS 2 (`/ap/mode_switch`, `/ap/arm_motors`, `/ap/experimental/takeoff`, `/ap/cmd_gps_pose`).
- Ở bài failsafe Tầng 3, drone RTL trước khi tới D nên hai tiêu chí lúc thả hiện KHONG DAT là đúng kịch bản; bài đạt khi mission_node NHUONG_QUYEN và drone tự về H.
- Tầng 3 dọn các node `drone_gd1`, Agent, SITL và Gazebo cũ trước mỗi lần chạy, tránh trường hợp node mồ côi của lần trước trả lời dịch vụ `/drone_gd1/drop`.

## Lua script trên FC

Mục 7.2 của đề cương: lập trình chạy trực tiếp trên Pixhawk, không cần build lại firmware. Chép `scripts/*.lua` vào thư mục `APM/scripts` trên thẻ SD, đặt `SCR_ENABLE = 1` (đã có trong `tarot650_base.param`), khởi động lại FC. Tham số do script tạo, chỉnh được trong Mission Planner (Full Parameter List):

| Script | Việc làm | Tham số (mặc định) |
|:---|:---|:---|
| `tha_tai.lua` | Đang AUTO, tới waypoint `THA_WP` (cách ≤ `THA_BAN_KINH`, lệch cao ≤ 0,5 m, đã dừng hạ) thì mở servo, chờ `THA_CHO` giây rồi chuyển RTL. Thả tay bằng công tắc `THA_RC` > 1700 µs, mặc định tắt (RC5–8 trên FC thật đã có chức năng, RC7 là RTL) | `THA_WP` 0 (tắt; đặt 4 cho `lua_mission.waypoints`), `THA_SERVO` 5, `THA_PWM` 1900, `THA_CHO` 3 s, `THA_BAN_KINH` 1,5 m, `THA_GIU_MS` 5000, `THA_RC` 0 (tắt) |
| `canh_bao.lua` | Cảnh báo lên Mission Planner khi `MOT_THST_HOVER` > `CBAO_GA_MAX`, hoặc đang bay với dòng ≥ `CBAO_PIN_A` mà áp < `CBAO_PIN_V`; nhắc lại mỗi `CBAO_LAP` giây | `CBAO_GA_MAX` 0,6, `CBAO_PIN_V` 21,6 V, `CBAO_PIN_A` 5 A, `CBAO_LAP` 30 s |

- Mission dùng với `tha_tai.lua` không cần lệnh `DO_SET_SERVO`: xem `docs/lua_mission.waypoints` (ở D treo 20 s ở 4 m, script thả rồi RTL). `THA_WP` mặc định 0 (tắt) để script không tự thả hay RTL với mission khác; mission `T1.5_mission.waypoints` đã có `DO_SET_SERVO` thì giữ 0. `start_sitl.ps1` chép sẵn hai script vào SITL bay tay.
- `CBAO_PIN_V = 21,6 V` (3,6 V/cell, 6S) là ngưỡng đề xuất để báo sớm trước failsafe `BATT_LOW_VOLT = 21,0 V`, chưa có số đo của nhóm; chỉnh lại sau khi đo áp có tải khi bay thật.
- Kiểm thử: `.\tools\run_lua.ps1` nạp hai script vào SITL, thử cảnh báo ga treo (đặt tạm `MOT_THST_HOVER` 0,65), cảnh báo pin (nâng tạm `CBAO_PIN_V` lên trên áp hiện tại khi đang bay), bay `lua_mission.waypoints` kiểm tra `THA_RC` mặc định 0, rồi tạm đặt `THA_RC` = 9 để thử thả tay sau khi hạ cánh.
