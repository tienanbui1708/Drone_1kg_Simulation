# Định hướng lập trình bay — Drone tải 1 kg (GĐ1)

Cập nhật: 17/12/2026 (ESP32 đã lắp, SITL lên 4.7.2, chốt RTL). 14/12: thay SiK bằng cầu WiFi ESP32. Áp dụng cho repo `Drone_1kg_Simulation` và phần lập trình
của báo cáo `Graduation_Thesis_Report_Drone_1kg`.

## 1. Mục tiêu

"Lập trình bay" trong GĐ1 là nhóm tự xây **lớp nhiệm vụ, thả tải và giám sát**
chạy trên nền ArduPilot Copter, cùng **quy trình kiểm chứng** từ mô phỏng đến
drone thật.

- Vòng ổn định (EKF3, PID, mixer): **không sửa code**, chỉ tinh chỉnh bằng tham số.
- Hạn nộp báo cáo: 21/12/2026. Bảo vệ: 13h30 06/01/2027.

## 2. Hệ thống

| Thành phần | Cấu hình | Trạng thái 17/12 |
|---|---|---|
| Khung / động lực | Tarot Iron Man 650, 4 × X4112S 400KV, cánh 15×5,5, 4 × XRotor 40A | Đã lắp, đã bay thử |
| Nguồn | LiPo 6S 6000 mAh → PM02 V3 → Matek PDB-HEX | Đạt (kiểm tra XT90 phía IN) |
| FC | Pixhawk 6C Mini (FMU STM32H743, IO STM32F103), ArduCopter V4.7.2 (fb773567), không có DDS | Có |
| GPS | Holybro M10, GPS1 | Có |
| RC | ELRS Pocket + SuperD, CRSF ở **TELEM2** | Có |
| Telemetry | Seeed XIAO ESP32-C3 + DroneBridge, **TELEM1**, MAVLink2 → WiFi UDP (thay SiK) | Đã lắp; laptop nhận `HEARTBEAT`, `ATTITUDE` (bench) |
| Servo thả tải | — | Chưa có |

## 3. Kiến trúc phần mềm

```
 RC ELRS ──CRSF──► TELEM2 ─┐
                           ▼
              ┌──────────────────────────┐
              │ Pixhawk 6C Mini           │
              │  ArduPilot: EKF3/PID/mixer│ ← chỉ tham số (.param)
              │  Lua (SD/APM/scripts):    │
              │   canh_bao.lua            │ ← cảnh báo ga treo, pin
              │   tha_tai.lua             │ ← thả tải theo waypoint / tay
              └────────────┬─────────────┘
                           │ TELEM1 · MAVLink2 · ESP32 WiFi (UDP)
              ┌────────────▼─────────────┐
              │ Laptop                    │
              │  Mission Planner          │
              │  mp_relay.py (chia luồng) │
              │  pymavlink: giám sát, log │
              │  ROS 2 (SITL: DDS;        │
              │   drone thật: MAVLink)    │
              └──────────────────────────┘
```

| Tầng | Code | Nguyên tắc thiết kế |
|---|---|---|
| Trên FC | Lua | Tự chủ: vẫn đúng khi mất liên lạc mặt đất |
| Mặt đất | pymavlink (`sim/`) | Mặc định chỉ đọc; lệnh ghi phải bật cờ |
| ROS 2 | `ros2_ws/src/drone_gd1` | SITL qua DDS. Drone thật: FC 4.7.2 không có DDS → node `giam_sat_mavlink` đọc MAVLink từ relay, chỉ đọc |
| Ổn định | `params/*.param` | Mỗi thay đổi là một file mới, có lý do |

## 4. Quy trình kiểm chứng 4 cấp

| Cấp | Môi trường | Đạt khi |
|---|---|---|
| 1. SITL | Đúng bản firmware của FC + `tarot650_real.param` | `tang1.py`, `tang_lua.py` đạt hết |
| 2. Gazebo | Tải tách rời, mô hình đúng khối lượng | Hành vi khớp SITL |
| 3. Bench | Drone thật, **không cánh**, USB rồi WiFi ESP32 | Script nạp được, PWM và telemetry đúng |
| 4. Bay thật | Có giấy phép, tăng tải 0 → 1 kg | Đạt ngưỡng an toàn ở mục 7 |

Không bỏ cấp. Mỗi cấp lưu log và bảng đạt/không đạt vào `logs/` (không đưa vào git)
và chép bảng tóm tắt vào báo cáo.

## 5. Ma trận tính năng

| Tính năng | SITL/Gazebo | Bench | Bay thật |
|---|---|---|---|
| `canh_bao.lua` | ✔ | ✔ | ✔ (xem trong log) |
| `tha_tai.lua` | ✔ | ✔ đọc PWM cổng thả | ✘ chưa có servo |
| Mission AUTO | ✔ | Nạp và đọc lại | ✔ |
| Giám sát pymavlink | ✔ | USB → WiFi | ✔ qua WiFi ESP32 |
| ROS 2 node | ✔ (DDS) | ✔ `giam_sat_mavlink` qua USB → WiFi | ✔ chỉ đọc, qua WiFi |
| Tăng tải 0 → 1 kg | Mô hình JSON | — | Tải buộc cố định |

## 6. Việc tồn đọng (ưu tiên từ trên xuống)

1. ~~Đồng bộ phiên bản~~ **Xong 16–17/12:** repo mô phỏng ghim Copter-4.7.2 (fb773567),
   `params/*.param` dùng tên mới (`WP_SPD`, `RTL_ALT_M`), chạy lại cả 3 tầng: đạt.
2. Chép `Params_13_12_26.param` thành `params/tarot650_real_20261213.param`; đối chiếu với `tarot650_base.param`.
3. `SCR_ENABLE=0` trên FC → đặt 1, chép **chỉ** `canh_bao.lua` (tham số `CBAO_*`).
4. **Xong (19/12):** `tha_tai.lua` mặc định `THA_RC=0` (tắt thả tay, nhóm chốt chỉ thả tự động ở D; RC7 là RTL). Servo móc ở MAIN OUT 5 (`THA_SERVO=5`). Đã chạy `run_lua.ps1` trên SITL 4.7.2: đạt.
4a. **RTL đã chốt (17/12):** bay thử ban đầu `RTL_ALT_M=15` (giữ nguyên FC), bay nhiệm vụ AUTO
    25 m như báo cáo và mô phỏng. Báo cáo đã ghi hai giai đoạn (18/12): bảng tham số Chương 5, bảng failsafe Chương 3. Doc nhóm (tab kịch bản
    lắp ráp) còn ô `RTL_ALT_M` ghi `1500`: sửa tay thành 15.
5. Cầu WiFi ESP32 ở TELEM1. **17/12: đã lắp Seeed XIAO ESP32-C3 + DroneBridge** (TX GPIO4, RX GPIO5),
   laptop nối WiFi của ESP nhận được `HEARTBEAT`, `ATTITUDE`. Còn lại:
   - ~~Lưu bộ tham số FC sau khi đổi `SERIAL1_*`~~ **Xong 18/12:** `Params_18_12_26_tu_tlog.param` (1025 tham số, trích từ tlog). `SERIAL1_PROTOCOL=2`, `SERIAL1_BAUD=115`; không tham số an toàn nào đổi so với 13/12.
   - **B2 đạt (18/12, bench trong nhà, không lắp cánh):** Mission Planner tải 1025/1025 tham số qua WiFi;
     node chạy cùng lúc 46 phút, 97 952 gói, mất 0,17 % khi liên kết ổn định (01:50–02:10, 30 gói/s).
     tlog của Mission Planner báo mất khoảng 10 %: do trạm lọc bản tin vị trí (0, 0) khi chưa có GPS fix, không phải mất thật.
     Cách chạy: Mission Planner và node chạy cùng lúc qua
     `tools/mp_relay_drone.ps1` (cần Python + `pymavlink` trên Windows). **17/12: trạm (`--nguon udp`, `--nhanh`) và node đạt trên SITL** với ESP32 giả trong WSL; 18/12 đạt với drone thật (Windows).
     Lỗi `start_sitl.sh`/`start_gz.sh` làm SITL 4.7.2 tự thoát đã sửa và push 18/12 (`789eb60`).
   - B3 (**không lắp cánh**): nhiễu WiFi với ELRS 2,4 GHz. Phải đạt trước khi lắp cánh.
     **18/12 (lần 1): chưa kết luận được.** Log SD của tay điều khiển chỉ có 1–3 dòng mỗi trường hợp
     (ghi log gán vào nút nhả, chỉ ghi khi đang giữ nút); node không có dữ liệu (trạm chạy `-KhongWsl`).
     Có được: lần C sau khi sửa script tải đủ 29/29 lượt 1025 tham số ở cả 10 m và 30 m (20,5 s/lượt,
     khoảng 2,4 KB/s, khoảng 20 % mức UART 115200: ArduPilot tự giới hạn tốc độ gửi tham số); không có
     STATUSTEXT failsafe RC. Cần đo lại: SD Logs với công tắc ON, trạm có nhánh WSL.
     **18/12 (lần 2, 16:20–17:23, 25 mW, không lắp cánh): ĐẠT (nhóm chốt tiêu chí và kết luận 18/12).** Áp tiêu chí đã chốt (so với trung vị thấp hơn của A, A'; 2 điểm RQly, 3 dB): C đạt mọi chỉ số; B vượt 1 điểm RQly (10 m 92 so với mốc 93, 30 m 75 so với 76) và 1 dB `1RSS` ở 10 m (−73 so với −72); kết luận đạt vì C (WiFi nặng nhất) không suy giảm, đo lại B ngoài trời cùng B4. Báo cáo Mục 6.5.2 đã ghi đủ. Trung vị `RQly`
     10 m / 30 m: A 95 / 81 %, B 92 / 75 %, C 96 / 82 %, A' 96 / 78 %; RSNR 30 m: 3, 2, 3, 0 dB. Không mẫu
     nào mất liên kết, không failsafe RC. WiFi (node): mất 0 % ở B và C, 51–53 gói/s; C tải đủ 22/22 lượt
     1025 tham số. A và A' (đều không ESP) đã lệch nhau khoảng 3 dB / 3 %, bằng ngưỡng đề xuất; C (WiFi nặng
     nhất) không suy giảm; B lệch (10 m: RSSI −4 dB) có dấu hiệu do vị trí (suy luận, chưa chứng minh).
     Theo đúng chữ tiêu chí, B không đạt. Đề xuất sửa tiêu chí: chênh lệch so với A/A' không vượt độ lệch
     A–A' cộng 2 % / 3 dB. Log: `logs/LOGS_SD_Card_RC/` (162000, 162438, 165107, 165427, 170622, 170911,
     171700, 172015); phân tích bằng `sim/b3_phan_tich.py`.
   - B4: tầm và tỉ lệ mất gói theo khoảng cách. Kiểm tra dòng 5 V cổng TELEM1 trước khi bay (B5).
   - Báo cáo (18/12): đã sửa Chương 1–5, 8, Tóm tắt, poster theo cầu WiFi ESP32; số đo trên bàn nằm ở Chương 6 mới (Mục 6.5.2).
6. `INS_LOG_BAT_MASK=1` để có FFT → bật notch (dự đoán khoảng 69 Hz) → AutoTune.
7. **Chốt (19/12):** giữ `MOT_BAT_CURR_MAX=60` và đầu chuyển XT60 phía IN trong GĐ1 (dòng treo đầy tải ước lượng 18–20 A); thay XT90 ở GĐ2. Kiểm tra nhiệt đầu nối sau mỗi chuyến có tải.
8. Kịch bản lắp ráp ghi RX ở TELEM1 → sửa thành TELEM2.
9. Gán AUTO vào một nấc công tắc SB trong các buổi thử mission.

## 7. Ngưỡng an toàn khi bay thật

- Tăng tải 0 → 0,25 → 0,5 → 0,75 → 1,0 kg.
- Dừng tăng nếu `MOT_THST_HOVER` > 0,50. Hạ cánh nếu > 0,60, sụt áp mạnh, nóng hoặc rung cao.
- Geofence 30 m / 100 m. RTL 15 m khi bay thử ban đầu, 25 m khi bay nhiệm vụ AUTO
  (`RTL_ALT_M`, bản 4.7.2). Chỉ xuống 10 m khi bãi bay đã xác nhận không có vật cao.
- Kênh 7 (RTL) và kênh 8 (dừng khẩn cấp) phải thử trước mỗi buổi.
- Chỉ bay ngoài trời khi đủ giấy phép.

## 8. Kế hoạch

| Thời gian | Việc | Đầu ra |
|---|---|---|
| 14–15/12 | Việc tồn đọng 1–4; chạy lại test SITL | Test đạt với đúng bộ param của FC |
| 16–18/12 | Bench qua USB: Lua, pymavlink, mission | Phần mềm đúng trên FC thật |
| Khi có ESP32 | Lắp TELEM1, bench qua WiFi, thử nhiễu ELRS, đo tầm và mất gói, chạy node ROS 2 | Giám sát không dây, ROS 2 với drone thật |
| 19–21/12 | Viết phần lập trình vào Chương 3–6 | Nộp báo cáo (9:00 21/12) |
| Sau 21/12 | (Nếu được bay) treo → notch → AutoTune → AUTO → tăng tải | Số liệu thực tế |
| 26/12–05/01 | Slide, demo, tập thuyết trình | Bảo vệ 06/01 |

## 9. Ánh xạ sang báo cáo

Theo `main.tex` của repo báo cáo (từ 18/12/2026 có 8 chương; thêm Chương 6 lập trình bay):

| Chương (thư mục) | Nội dung lập trình bay đưa vào |
|---|---|
| 2. Cơ sở lý thuyết (`S2/`) | MAVLink, telemetry radio hoặc cầu WiFi, Lua và ROS 2 (Mục 2.6.5) |
| 3. Phân tích và thiết kế hệ thống (`S3/`) | Kiến trúc, lý do chọn cầu WiFi ESP32 (Mục 3.5), sơ đồ cổng và đấu dây |
| 4. Mô phỏng drone (`S4/`) | Bài MP1.x–MP3.x, kết quả Lua (MP1.9), ROS 2 qua DDS |
| 5. Hiện thực Drone giai đoạn 1 (`S5/`) | Tham số FC, bước nối ESP32 vào TELEM1 |
| 6. Lập trình bay, hệ thống nhiệm vụ, thả tải và giám sát tự động (`S6/`) | Kiến trúc phần mềm, quy tắc an toàn, AUTO + Lua so với ROS 2, lưu đồ `tha_tai.lua`, `canh_bao.lua`, cầu WiFi và node giám sát (B2, B3), kiểm chứng 4 cấp, hiện trạng, kế hoạch F1–F10, M1–M8 |
| 7. Thực nghiệm, đánh giá và an toàn bay (`S7/`) | `S7_01` thiết lập, `S7_02` kết quả đo, `S7_03` bay thử, `S7_04` failsafe, geofence, quy trình bench và tăng tải |
| 8. Kết luận (`S8/`) | Tổng kết phần lập trình GĐ1 |

Ký hiệu không trùng: mô phỏng MP1.x (trong repo T1.x), bay thật T0–T8, test lỗi F1–F10,
phép đo M1–M8, chức năng ứng dụng A1–A7, bench cầu WiFi B1–B5.

Số chưa đo ghi là "ước lượng". Không đưa số mô phỏng vào ô số đo thật. Ô chưa có số dùng `\chuaDo`.

## 10. Definition of Done

- [ ] SITL và FC cùng phiên bản; `tarot650_real.param` có trong repo.
- [ ] `canh_bao.lua` chạy trên FC thật.
- [ ] `tha_tai.lua` đạt SITL, Gazebo và bench (PWM).
- [ ] Giám sát pymavlink và node ROS 2 chạy qua USB và WiFi ESP32, xuất CSV.
- [ ] Mission AUTO nạp và đọc lại khớp trên FC thật.
- [ ] Bảng so sánh mô phỏng với thực tế (hoặc với bench).
- [ ] Chương 4–7 có sơ đồ, lưu đồ, bảng kết quả tương ứng.



Ba hạng mục thể hiện tính KTMT trong đồ án
# Ba hạng mục khẳng định đóng góp KTMT — Drone tải 1 kg (GĐ1)

Cập nhật: 13/12/2026. Bổ sung cho `docs/DINH_HUONG_LAP_TRINH_BAY.md`.

## 0. Định vị đề tài

**Tên gọi đề xuất:** Thiết kế và kiểm chứng hệ thống phần mềm bay tự động cho drone
tải 1 kg trên nền autopilot mã nguồn mở.

- Nhóm **không viết lại autopilot**. ArduPilot đảm nhận ổn định (EKF, PID, mixer).
- Đóng góp của nhóm nằm ở ba hạng mục:
  1. Bộ kiểm thử lỗi tự động trên SITL.
  2. Đo định lượng truyền thông và thời gian thực.
  3. Ứng dụng lập kế hoạch và giám sát nhiệm vụ.
- Câu trả lời mẫu cho hội đồng: *"Nhóm không viết lại autopilot mà xây hệ thống nhiệm vụ,
  công cụ kiểm chứng tự động và ứng dụng điều khiển trên nền autopilot, có số đo từ
  mô phỏng đến drone thật."*

| Hạng mục | Cần phần cứng mới? | Hạn |
|---|---|---|
| 1. Kiểm thử lỗi tự động | Không | Trước 21/12 |
| 2. Đo truyền thông, thời gian thực | ESP32 (cầu WiFi) | Phương pháp trước 21/12, số đo khi lắp ESP32 |
| 3. Ứng dụng nhiệm vụ | ESP32 (cho bản chạy với drone thật) | Bản tối giản cho demo 06/01 |

---

## 1. Bộ kiểm thử lỗi tự động trên SITL

### Mục tiêu
Chứng minh hệ thống phản ứng đúng khi có lỗi, bằng test tự động lặp lại được,
không cần bay thật.

### Phạm vi
- Mở rộng `sim/tang1.py` hoặc tạo `sim/tang_loi.py`. Dùng lại `common.py`.
- Chạy trên SITL **cùng bản firmware với FC**, nạp `tarot650_real.param`,
  ở mô hình tải 0 kg và 1 kg.

### Danh sách test

| Mã | Lỗi giả lập | Cách tạo | Kết quả mong đợi (theo param 13/12) | Tiêu chí đạt |
|---|---|---|---|---|
| F1 | Mất RC khi Loiter | Tham số mô phỏng lỗi RC | Failsafe RC → RTL (`FS_THR_ENABLE=1`) | Chuyển RTL trong ≤ thời gian `RC_FS_TIMEOUT` + 1 s |
| F2 | Mất RC khi AUTO | Như F1 | Theo `FS_OPTIONS` hiện tại | Hành vi khớp tham số |
| F3 | Pin yếu | Hạ áp pin mô phỏng xuống < `BATT_LOW_VOLT` (21,0 V) | RTL (`BATT_FS_LOW_ACT=2`) | Chuyển RTL, có thông báo |
| F4 | Pin cực yếu | Hạ áp < `BATT_CRT_VOLT` (20,4 V) | Land tại chỗ (`BATT_FS_CRT_ACT=1`) | Chuyển Land |
| F5 | Mất GPS khi Loiter | Tham số tắt GPS mô phỏng | Failsafe EKF (`FS_EKF_ACTION=1`) | Không trôi mất kiểm soát, đổi chế độ đúng |
| F6 | Vượt hàng rào độ cao | Lệnh lên > 30 m | Fence action (`FENCE_ACTION=1`) | Không vượt quá `FENCE_ALT_MAX` + biên |
| F7 | Vượt bán kính | Bay ra > 100 m | Như F6 | Như F6 |
| F8 | Mất telemetry mặt đất | Ngắt kết nối script/relay | Không có hành động (`FS_GCS_ENABLE=0`), Lua vẫn chạy | Mission tiếp tục, `canh_bao.lua` vẫn gửi cảnh báo |
| F9 | Ga treo cao do tải nặng | Mô hình tải 1 kg (hoặc nặng hơn) | `canh_bao.lua` cảnh báo | Có thông báo khi vượt ngưỡng |
| F10 | Thả tải khi chưa đủ điều kiện | Tới waypoint thả nhưng còn cao hoặc đang bay ngang | `tha_tai.lua` không mở servo | PWM cổng thả không đổi |

> Tên tham số mô phỏng lỗi (nhóm `SIM_*`) phải tra theo đúng bản firmware SITL
> trước khi viết test. Không ghi tên tham số vào báo cáo khi chưa kiểm tra.

### Yêu cầu kỹ thuật
- Mỗi test là một hàm độc lập: khởi tạo → tạo lỗi → chờ phản ứng có timeout →
  kiểm tra → khôi phục.
- Xác nhận bằng dữ liệu MAVLink (`HEARTBEAT.custom_mode`, `STATUSTEXT`,
  `GLOBAL_POSITION_INT`, `SERVO_OUTPUT_RAW`), không xác nhận bằng mắt.
- Xuất `logs/fault_<ngày>.csv`: mã test, tải, thời điểm tạo lỗi, thời điểm phản ứng,
  độ trễ, chế độ cuối, đạt/không đạt.
- Một lệnh chạy toàn bộ, ví dụ `tools/run_fault.ps1`.

### Đầu ra cho báo cáo
- S4: thiết kế khung test, lưu đồ một test mẫu, bảng kết quả F1–F10 × 2 mức tải, độ trễ phản ứng (mô phỏng).
- S7 (`S7_04`): đối chiếu bảng với cấu hình failsafe của FC thật.

---

## 2. Đo định lượng truyền thông và thời gian thực

### Mục tiêu
Mô tả và đo các đường truyền dữ liệu trong hệ thống. Đây là nội dung "mạch điều khiển
và phương thức giao tiếp" của đồ án.

### 2.1. Sơ đồ giao tiếp (viết trước 21/12)

| Liên kết | Giao thức / lớp vật lý | Thiết bị |
|---|---|---|
| FC → ESC | PWM 490 Hz, 1100–1940 µs | MAIN OUT 1–4 (qua IO STM32F103) |
| RX → FC | CRSF qua UART, 420 kbaud | SuperD → TELEM2 |
| TX ↔ RX | ELRS 2,4 GHz, 150 Hz | Pocket ↔ SuperD |
| FC ↔ laptop | MAVLink2 qua UART 115200 → ESP32 → WiFi 2,4 GHz (UDP) | TELEM1 |
| FC ↔ laptop (bench) | MAVLink2 qua USB | USB-C |
| FC ↔ GPS / la bàn | UART (GPS), I2C (la bàn) | GPS1 |
| FC ↔ IMU, áp kế | SPI (nội bộ bo mạch) | ICM-42688-P, BMI055, MS5611 |
| PM02 → FC | Analog (áp, dòng) + nguồn 5,2 V | POWER |

> Giao tiếp nội bộ (SPI, I2C) đối chiếu lại với tài liệu kỹ thuật Holybro trước khi
> đưa vào báo cáo.

### 2.2. Các phép đo

| Mã | Đại lượng | Phương pháp | Môi trường |
|---|---|---|---|
| M1 | Độ trễ khứ hồi MAVLink | Gửi `TIMESYNC` hoặc lệnh có `COMMAND_ACK`, đo thời gian | SITL, USB, WiFi |
| M2 | Tỉ lệ mất gói | Đếm khoảng trống trong số thứ tự gói MAVLink (node ROS 2 có sẵn ở `/drone/lien_ket`) | USB, WiFi |
| M3 | Chất lượng sóng | RSSI WiFi phía laptop (Windows: `netsh wlan show interfaces`) kèm mất gói M2; LQ/RSSI ELRS trên tay RC khi bật/tắt WiFi | WiFi, theo khoảng cách 10/50/100 m |
| M4 | Tần số thực của luồng telemetry | Đếm số gói mỗi loại/giây so với tần số yêu cầu | USB, WiFi |
| M5 | Chu kỳ vòng lặp Lua | Ghi `millis()` mỗi lần `update()` vào log (`logger:write`) | SITL, FC thật |
| M6 | Độ trễ thả tải | Thời điểm tới waypoint → thời điểm PWM cổng thả đổi | SITL, bench |
| M7 | Độ trễ failsafe | Lấy từ bộ test hạng mục 1 | SITL |
| M8 | Băng thông kênh telemetry | Byte/giây thực tế so với giới hạn UART 115200 baud của TELEM1 | WiFi |

### Yêu cầu kỹ thuật
- Script đo: `sim/do_truyen_thong.py`. Chuỗi kết nối truyền qua tham số dòng lệnh.
- Mỗi phép đo lặp ≥ 100 mẫu. Báo cáo trung bình, trung vị, phân vị 95, lớn nhất.
- Đo M3 ngoài trời chỉ cần drone trên mặt đất, không lắp cánh.
- Xuất `logs/comm_<ngày>_<môi trường>.csv`.

### Đầu ra cho báo cáo
- S3: sơ đồ khối giao tiếp, sơ đồ luồng dữ liệu.
- S6 (`S6_02`): bảng và đồ thị so sánh SITL, USB và WiFi. Đồ thị RSSI và mất gói theo khoảng cách.

---

## 3. Ứng dụng lập kế hoạch và giám sát nhiệm vụ

### Mục tiêu
Một ứng dụng của nhóm, nối lý thuyết, mô phỏng, script trên FC và drone thật.
Đáp ứng yêu cầu "điều khiển drone qua máy tính hoặc app" của đồ án.

### Chức năng (bản tối giản cho 06/01)

| # | Chức năng | Mô tả |
|---|---|---|
| A1 | Nhập nhiệm vụ | Điểm cất cánh, điểm thả (chọn trên bản đồ), độ cao, tốc độ, khối lượng hàng |
| A2 | Kiểm tra khả thi | Dùng mô hình của `gen_models.py`: ga treo, dòng, thời gian bay ước lượng theo khối lượng. Cảnh báo hoặc chặn nếu ga treo > 0,50, vượt geofence, hoặc thời gian bay vượt quỹ pin 80% |
| A3 | Sinh mission | Takeoff → waypoint → điểm thả → RTL. Đặt tham số `THA_` cho `tha_tai.lua` |
| A4 | Nạp và kiểm tra | Nạp qua MAVLink, đọc lại, so khớp từng điểm |
| A5 | Giám sát | Vị trí trên bản đồ, độ cao, tốc độ, chế độ, áp và dòng pin, ga treo, cảnh báo `STATUSTEXT`, trạng thái thả tải |
| A6 | Ghi log | CSV telemetry kèm thông tin nhiệm vụ |
| A7 | Lệnh có xác nhận | Đổi chế độ (AUTO, RTL, Land) qua hộp thoại xác nhận, cần cờ cho phép |

Ngoài bản tối giản (chỉ làm nếu còn thời gian): xem lại chuyến bay từ log,
so sánh dự đoán và thực tế ngay trên giao diện.

### Kiến trúc đề xuất
- Backend Python: pymavlink (dùng lại `common.py`), mô hình khả thi tách thành module.
- Giao diện: web đơn giản có bản đồ (ví dụ Leaflet), hoặc desktop.
- Kết nối: SITL → USB → WiFi ESP32, chọn bằng cấu hình.
- Chạy song song với Mission Planner qua `mp_relay.py`.
- Thư mục gợi ý: `app/` (`backend/`, `frontend/`, `model/`).

### Quy tắc an toàn
- Mặc định chỉ đọc. Nạp mission và đổi chế độ phải bật cờ và xác nhận.
- Không có chức năng arm từ ứng dụng trên drone thật. Arm bằng tay RC.
- Không gửi `RC_CHANNELS_OVERRIDE` hay lệnh motor.
- Tay RC luôn ưu tiên. Ứng dụng không thay thế kênh dừng khẩn cấp.

### Kiểm thử ứng dụng
1. SITL tải 0 kg và 1 kg: nhiệm vụ trọn vẹn, có thả tải.
2. Gazebo: tải tách khỏi drone tại điểm thả.
3. Bench (không cánh): nạp và đọc lại mission, giám sát qua USB rồi WiFi ESP32.
4. Bay thật (nếu được phép): giám sát qua WiFi ESP32. Thả tải chỉ khi có servo.

### Đầu ra cho báo cáo và demo
- S3: kiến trúc ứng dụng, sơ đồ tuần tự nạp mission.
- S5: hiện thực mô hình khả thi, sinh mission, giao diện.
- S6 (`S6_02`): sai số khả thi (dự đoán và SITL, sau đó và thực tế), thời gian nạp mission.
- Demo 06/01: nhập nhiệm vụ → kiểm tra → nạp → chạy trên SITL/Gazebo, kèm drone thật
  kết nối qua WiFi ESP32.

---

## 4. Lịch thực hiện

| Thời gian | Hạng mục 1 | Hạng mục 2 | Hạng mục 3 |
|---|---|---|---|
| 14–15/12 | Đồng bộ firmware SITL, viết F1–F5 | Sơ đồ giao tiếp 2.1 | Thiết kế, tách mô hình khả thi |
| 16–18/12 | F6–F10, xuất CSV | Đo M1, M2, M4, M5 trên SITL và USB | A1–A3 trên SITL |
| 19–21/12 | Đưa kết quả vào báo cáo | Viết phương pháp đo WiFi | Viết thiết kế vào báo cáo |
| Khi có ESP32 | — | Đo M1–M4, M8 qua WiFi, M3 theo khoảng cách | A4–A5 với drone thật (bench) |
| 22/12–05/01 | Chạy lại nếu đổi param | Bổ sung số đo | A6–A7, hoàn thiện demo |

## 5. Definition of Done

- [ ] F1–F10 chạy tự động bằng một lệnh, đạt ở cả 0 kg và 1 kg, có CSV.
- [ ] Sơ đồ giao tiếp đã đối chiếu tài liệu Holybro.
- [ ] M1, M2, M4, M5 có số đo trên SITL và USB. M1–M4, M8 có số đo qua WiFi.
- [ ] Ứng dụng chạy trọn nhiệm vụ trên SITL và Gazebo, nạp và đọc lại mission trên
      FC thật, giám sát qua WiFi ESP32 (pymavlink và ROS 2).
- [ ] Mọi số liệu ghi rõ nguồn: "mô phỏng", "bench", "bay thật" hoặc "ước lượng".
- [ ] Mỗi hạng mục có mục tương ứng trong S3, S4, S5, S6 của báo cáo.
