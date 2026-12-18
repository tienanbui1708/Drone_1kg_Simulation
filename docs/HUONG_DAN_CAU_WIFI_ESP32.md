# Cầu WiFi ESP32 — telemetry MAVLink và giám sát ROS 2 (GĐ1)

Cập nhật: 18/12/2026 (quy trình B3, B4; kết quả B2, B3). 17/12: sơ đồ đấu dây XIAO ESP32-C3. 14/12: thay SiK bằng cầu WiFi ESP32 ở TELEM1.
Firmware FC tham chiếu: ArduCopter V4.7.2 (fb773567). Tên tham số dưới đây theo bản này.

## 1. Sơ đồ

```
 Pixhawk 6C Mini                ESP32 (AP WiFi)               Laptop (Windows 10)
 TELEM1 UART ──MAVLink2──► firmware cầu MAVLink ──UDP 14550──► mp_relay.py
                                                                  ├─► Mission Planner (5780)
                                                                  └─► WSL2: node ROS 2 (UDP 14551)
```

- ROS 2 chạy ở laptop, **không** chạy trên FC. FC không cần DDS.
- Node `giam_sat_mavlink` chỉ nghe, không gửi gói nào lên FC.
- RC (ELRS, TELEM2) vẫn là đường điều khiển chính. Mất WiFi không ảnh hưởng bay
  (`FS_GCS_ENABLE=0`).

## 2. Phần cứng

### 2.1. Chọn bo ESP32

Dùng ESP32, không dùng ESP8266 (ESP-01 chỉ chịu 3,3 V, UART chung với cổng nạp,
firmware mavesp8266 ít cập nhật).

Tiêu chí: **có đầu nối ăng-ten ngoài (U.FL/IPEX)**, có chân 5V, nhẹ, được
DroneBridge for ESP32 hỗ trợ. Khung carbon chắn sóng nên ăng-ten in trên mạch (PCB) cho tầm kém.

| Thứ tự | Bo | Lý do |
|---|---|---|
| 1 (nên dùng) | Seeed Studio XIAO ESP32-C3 hoặc XIAO ESP32-S3 | Nhỏ (21 × 17,5 mm), vài gram, USB-C, chân 5V, bán kèm ăng-ten ngoài U.FL |
| 2 | ESP32 DevKitC dùng module **WROOM-32U** (chữ U = đầu U.FL) + ăng-ten 2,4 GHz | Phổ biến, rẻ, dễ mua; to và nặng hơn |
| Tránh | ESP32-C3 SuperMini, DevKit WROOM-32 thường (ăng-ten PCB), ESP-01/ESP8266 | Tầm ngắn hoặc nguồn/UART bất tiện |

- Trước khi mua: kiểm tra chip (C3, S3, ESP32...) có trong danh sách bản phát hành DroneBridge.
- Mua thêm 1 bo dự phòng.
- Ăng-ten dựng đứng, đặt xa ăng-ten ELRS SuperD và xa dây nguồn chính.

### 2.2. Đấu dây TELEM1 (JST-GH 6 chân) với Seeed XIAO ESP32-C3

Thứ tự chân TELEM1 theo chuẩn Pixhawk. **Đối chiếu sơ đồ chân Pixhawk 6C Mini của Holybro** trước khi hàn.

| TELEM1 | Tín hiệu | Chân XIAO | GPIO | Bench (B1–B4) | Bay (B5) |
|---|---|---|---|---|---|
| 1 | 5V | 5V | — | **Không nối** | Nối qua diode (xem 2.3) |
| 2 | TX (FC phát) | **D3** (RX của ESP) | 5 | Nối | Nối |
| 3 | RX (FC nhận) | **D2** (TX của ESP) | 4 | Nối | Nối |
| 4 | CTS | — | — | Bỏ trống | Bỏ trống |
| 5 | RTS | — | — | Bỏ trống | Bỏ trống |
| 6 | GND | GND | — | Nối | Nối |

XIAO nhìn từ mặt linh kiện, cổng USB-C quay lên trên:

```
                                   USB-C
                                  ┌───┤     ├───┐
                             D0 ○ │             │ ○ 5V   ◄──|◄── TELEM1 chân 1 (5V, chỉ khi bay)
                             D1 ○ │             │ ○ GND  ─────── TELEM1 chân 6 (GND)
TELEM1 chân 3 (RX) ◄───────  D2 ○ │    XIAO     │ ○ 3V3
TELEM1 chân 2 (TX) ───────►  D3 ○ │  ESP32-C3   │ ○ D10
                             D4 ○ │             │ ○ D9
                             D5 ○ │             │ ○ D8
                             D6 ○ │             │ ○ D7
                                  └─────────────┘
```

- **Cấu hình DroneBridge:** UART TX = GPIO `4`, UART RX = GPIO `5`, không khai báo RTS/CTS.
  Trang cấu hình dùng **số GPIO**, không phải số D in trên bo.
- **Nối chéo TX ↔ RX.** TX nối TX thì không có dữ liệu.
- Cả hai bên mức logic 3,3 V: nối thẳng, không cần mạch chuyển mức.
- CTS/RTS bỏ trống vì `BRD_SER1_RTSCTS=0` (param 13/12, bản 4.7.2).
- Không dùng D6/D7 (chân TX/RX mặc định), D0, D8, D9 (chân strapping).
- Dây: cắt một đầu sợi JST-GH 6 chân đi kèm FC, hàn vào chân XIAO. Bench chỉ cần 3 sợi (TX, RX, GND),
  khi bay thêm sợi 5V. Bọc co nhiệt, cố định ESP bằng băng dính 2 mặt hoặc dây rút.
- **Trạng thái 17/12:** sơ đồ **chưa được kiểm chứng**. MAVLink Inspector mới thấy `Comp 68` (ESP),
  chưa thấy `Comp 1` (FC). Đạt khi có `HEARTBEAT` từ `Comp 1`.

### 2.3. Nguồn

| Giai đoạn | Cách cấp | Nối sang FC |
|---|---|---|
| Bench B1–B4 (**không lắp cánh**) | Cáp USB riêng của ESP (từ laptop hoặc sạc dự phòng) | **Chỉ TX, RX, GND.** Không nối chân 5V |
| Bay B5 | 5 V từ chân 1 TELEM1, **sau khi** đã đối chiếu dòng tối đa của cổng trong tài liệu Holybro. Nếu không đủ: BEC 5 V riêng từ PDB | TX, RX, GND (+ 5V nếu lấy từ TELEM1) |

- ESP32 khi phát WiFi kéo dòng đỉnh khoảng vài trăm mA (ước lượng, xem datasheet bo).
- Không cắm USB của ESP khi đang cấp 5 V từ FC: tránh hai nguồn 5 V nối vào nhau.
- XIAO ESP32-C3: chân 5V là ngõ ra từ USB. Cấp nguồn ngoài vào chân này phải qua **diode
  (nên dùng Schottky), anode phía nguồn, cathode phía chân 5V** (theo mô tả sản phẩm).
- XIAO ESP32-C3 **không có ăng-ten trên mạch**, chỉ có đầu U.FL. Không có ăng-ten ngoài thì
  gần như không phát được. Phải lắp ăng-ten trước khi cấp nguồn thử.
- GND luôn chung giữa FC và ESP.

#### Diode chống dòng ngược (chỉ cần khi bay, lấy 5 V từ FC)

Linh kiện chọn: **SS54, vỏ SMB (DO-214AA), Schottky 5 A 40 V** (có sẵn trong kho).
Thay thế được: SS54 SMC (to hơn, cùng thông số); SS210 SMA 2 A 100 V (sụt áp cao hơn,
XIAO còn khoảng 4,2–4,4 V, ước lượng); hoặc loại chân cắm 1N5819 / 1N5822.

```
TELEM1 chân 1 (5V) ──►|── chân 5V của XIAO
                  anode  cathode (đầu có vạch)
```

- **Vạch cathode quay về phía XIAO.**
- Sụt áp qua diode khoảng 0,3–0,45 V ở dòng ESP32 (ước lượng theo datasheet): XIAO nhận
  khoảng 4,6 V, vẫn đủ cho bộ hạ áp 3,3 V trên mạch.
- Hàn thẳng vào dây (SMD):
  1. Kẹp diode bằng nhíp hoặc dán băng dính chịu nhiệt cho khỏi trượt.
  2. Tráng thiếc một đầu, hàn dây vào, rồi mới làm đầu còn lại. Mỗi lần chấm 2–3 s.
  3. Kiểm tra chiều vạch **trước** khi bọc co nhiệt, rồi bọc kín cả diode.
- Kiểm tra bằng đồng hồ trước khi cắm XIAO:
  - Thang diode: chiều thuận (đỏ ở anode, đen ở cathode) khoảng 0,2–0,4 V; chiều ngược không thông.
  - Cấp 5 V ở đầu anode: đầu cathode khoảng 4,5–4,7 V.

#### Dây nối

- **Dùng sợi cáp JST-GH 6 chân đi kèm Pixhawk 6C Mini** (đầu đã bấm sẵn, cắm vừa TELEM1):
  1. Cắt đầu bên kia, giữ 4 sợi 5V, TX, RX, GND. Cắt ngắn CTS, RTS và bọc co nhiệt.
  2. Cắt sợi 5V, hàn SS54 vào giữa như sơ đồ trên.
  3. Hàn thẳng đầu dây vào chân XIAO, không qua dupont.
- Cần nối dài: dùng **dây silicon mềm 26 AWG** (hoặc 28 AWG).

| Loại dây | Dùng? | Lý do |
|---|---|---|
| Dây silicon 26/28 AWG | Nên dùng | Mềm, chịu rung, chịu nhiệt khi hàn, dư cho dòng < 1 A |
| Dây đơn lõi cứng (breadboard) | Không | Rung lâu gãy lõi, khó phát hiện |
| Dây dupont cắm rời | Không dùng khi bay | Rung dễ tuột. Bench dùng tạm được |
| Dây 18–22 AWG | Không cần | Nặng, cứng, khó hàn vào chân XIAO |

- Dây ngắn nhất có thể, khoảng 10–20 cm.
- Xoắn nhẹ TX, RX, GND với nhau. Đi dây xa dây nguồn ESC và ăng-ten ELRS.
- Cố định dây vào khung bằng dây rút để mối hàn không chịu lực rung.
  Chấm keo nóng ở chỗ dây ra khỏi XIAO để chống gãy chân hàn.

### 2.4. Nạp firmware và cấu hình ESP

1. Nạp DroneBridge for ESP32 (trình nạp web hoặc `esptool`) theo hướng dẫn của DroneBridge.
   Lúc nạp **không nối** với FC.
2. Laptop kết nối WiFi do ESP phát, mở trang cấu hình (địa chỉ theo tài liệu DroneBridge).
3. Đặt: chân TX/RX khớp dây đã hàn, baud UART **115200**, giao thức MAVLink,
   **đổi mật khẩu WiFi mặc định**, chọn kênh WiFi (thử ở B3).
4. Ghi lại phiên bản DroneBridge và cấu hình đã dùng vào log bench.

### 2.5. Kiểm tra nhanh (B1/B2, **không lắp cánh**)

1. FC cắm USB laptop. ESP cấp nguồn USB riêng, nối TX/RX/GND sang FC.
2. Laptop vào WiFi của ESP. Mission Planner → UDP → cổng 14550.
3. Đạt khi: có heartbeat, tải được tham số.
4. Không có dữ liệu, kiểm tra theo thứ tự: TX/RX đảo chưa → baud hai bên khớp chưa →
   `SERIAL1_PROTOCOL=2` chưa → đã khởi động lại FC chưa → GND chung chưa.

## 3. Tham số FC (4.7.2)

| Tham số | Giá trị | Lý do |
|---|---|---|
| `SERIAL1_PROTOCOL` | 2 | MAVLink2 ở TELEM1 (hiện đang -1) |
| `SERIAL1_BAUD` | 115 | 115200, phải khớp baud UART của ESP. Có thể lên 921 nếu firmware cầu hỗ trợ |
| `SERIAL1_OPTIONS` | 0 | Giữ nguyên |

Lưu thành file mới `params/tarot650_real_<ngày>.param`, không sửa `tarot650_base.param`.
Không đụng `FS_*`, `FENCE_*`, `RC*_OPTION`.

## 4. Mạng laptop (Windows 10 + WSL2)

- Laptop kết nối vào WiFi do ESP32 phát. Firmware cầu gửi MAVLink tới UDP 14550.
- Windows 10 **không có** chế độ mạng mirrored của WSL2. Gói UDP từ ESP chỉ tới Windows,
  không tự vào WSL. Vì vậy với drone thật, trạm `sim/mp_relay.py` chạy bằng **Python trên
  Windows** (không chạy trong WSL như khi dùng SITL):
  1. Trạm nghe ESP ở UDP 14550 (`--nguon udp:0.0.0.0:14550`), nhớ địa chỉ ESP từ gói đầu tiên.
  2. Mission Planner nối TCP 127.0.0.1 cổng 5780, hai chiều như khi dùng SITL.
  3. Nhánh sang WSL (`--nhanh <IP WSL>:14551`) **chỉ gửi một chiều**, nhận dữ liệu gốc chưa lọc.
     Trạm không đọc gì từ nhánh, nên node ROS 2 không gửi được lệnh lên FC.
  4. Node ROS 2 nghe `udpin:0.0.0.0:14551`.
- Một lệnh làm tất cả, tự lấy IP WSL mỗi lần chạy (IP đổi sau mỗi lần WSL khởi động lại):

```powershell
pip install pymavlink                 # một lần, Python 3 trên Windows
.\tools\mp_relay_drone.ps1            # tiền cảnh; Ctrl+C để tắt
.\tools\mp_relay_drone.ps1 -KhongWsl  # chỉ Mission Planner, không có nhánh ROS 2
```

- **Thứ tự bắt buộc:** tắt Mission Planner → chạy `mp_relay_drone.ps1` → mở Mission Planner →
  Connect **TCP** `127.0.0.1` cổng `5780`. Mission Planner khi mở tự nghe UDP 14550 và 14551; nếu
  mở trước, trạm báo `KHONG MO DUOC UDP 0.0.0.0:14550` (WinError 10048 hoặc 10013). Trạm giữ
  cổng một mình (`SO_EXCLUSIVEADDRUSE`), Mission Planner mở sau không chen vào được.
- Cho phép Python qua Windows Firewall khi Windows hỏi lần đầu: tick **cả Private và Public**
  (WiFi của ESP không có internet nên Windows xếp vào Public). Lỡ bỏ sót: Start → `firewall` →
  Allow an app through Windows Firewall → Change settings → tick Public ở mọi dòng `python.exe`.
  Nếu bị chặn, trạm vẫn chạy nhưng không có dòng `Nhan du lieu drone tu ...`.
- Lần đầu chạy `.ps1` mà báo "running scripts is disabled": `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.
- Trạm đang chạy trong WSL cho SITL (`.\tools\mp_relay.ps1`) cũng giữ cổng 5780: tắt nó
  (`.\tools\mp_relay.ps1 -Tat`) trước khi chạy `mp_relay_drone.ps1`.
- Thử node trên SITL trước khi có ESP32 (cùng WSL, không cần IP):
  `.\tools\mp_relay.ps1 -Nhanh 127.0.0.1:14551`, chạy một bài SITL, rồi chạy node như mục 5.
- Cổng đã dùng: 5780 (relay MP), 9002 (Gazebo), 2019 (DDS SITL), 14550 (ESP → relay),
  14551 (relay → WSL). Khi chạy SITL thì không chạy chung với drone thật.

## 5. Chạy node ROS 2

Package được build một lần bằng `bash tools/setup/build_drone_gd1.sh` (workspace `~/ros2_ws`,
liên kết tới thư mục repo, sửa code không cần build lại). Mọi lệnh Windows (trạm, script `sim`)
chạy tại thư mục gốc của repo.

Chạy trạm trên Windows trước (`.\tools\mp_relay_drone.ps1`, không có `-KhongWsl`), rồi trong WSL:

```bash
source /opt/ros/jazzy/setup.bash
source ~/ros2_ws/install/setup.bash
REPO=$(readlink -f ~/ros2_ws/src/drone_gd1/../../..)   # thư mục repo, suy từ liên kết của build_drone_gd1.sh
ros2 run drone_gd1 giam_sat_mavlink --ros-args \
    -p ket_noi:=udpin:0.0.0.0:14551 -p csv_dir:=$REPO/logs
```

`~/.bashrc` không tự nạp ROS 2; muốn khỏi gõ hai dòng `source`, chạy một lần:
`echo 'source /opt/ros/jazzy/setup.bash; source ~/ros2_ws/install/setup.bash' >> ~/.bashrc`.
Node tự tạo thư mục `csv_dir` nếu chưa có, nên gõ sai đường dẫn sẽ không báo lỗi: kiểm tra dòng
`Ghi CSV: ...` trong log của node.

Kiểm tra:
```bash
ros2 topic echo /drone/che_do
ros2 topic echo /drone/lien_ket
ros2 topic hz /drone/gps
```

Bench qua USB (không qua WiFi): trạm chỉ nhận UDP, không đọc cổng COM. Chuyển USB vào WSL
bằng usbipd rồi chạy node với `-p ket_noi:=/dev/ttyACM0 -p baud:=115200`. Khi đó Windows
mất cổng COM, Mission Planner không nối USB cùng lúc được.

CSV ghi ở `logs/ros2_giam_sat_<ngày>_<giờ>.csv` (không commit).

## 6. Quy trình kiểm tra

| Bước | Điều kiện | Đạt khi |
|---|---|---|
| B1. Bench USB | Drone **không lắp cánh**, nguồn USB | Node nhận heartbeat, topic có dữ liệu, CSV ghi được |
| B2. Bench WiFi | **Không lắp cánh**, pin cắm, ESP ở TELEM1 | Như B1 qua WiFi; Mission Planner và node chạy cùng lúc |
| B3. Nhiễu ELRS | **Không lắp cánh**, bật tay RC, WiFi đang truyền | LQ/RSSI ELRS trên tay RC không giảm rõ so với khi tắt ESP. Chỉnh kênh WiFi, tách ăng-ten ESP xa ăng-ten SuperD |
| B4. Tầm mặt đất | Drone trên mặt đất, **không lắp cánh**, ngoài trời | Đo tỉ lệ mất gói (`/drone/lien_ket`) ở 10/50/100 m |
| B5. Bay | Đủ giấy phép, trong geofence 30 m / 100 m | Giám sát liên tục; mất WiFi thì drone vẫn bay đúng theo RC |

Không bỏ bước. B3 phải đạt trước khi lắp cánh.
Kết quả đã có: **B2 đạt (18/12/2026, trong nhà, cự li gần)**. Mission Planner tải 1025/1025 tham số
qua WiFi; node chạy cùng lúc 46 phút, mất gói 0,17 % khi liên kết ổn định (số từ CSV của node).

### 6.1. Quy trình B3: nhiễu giữa WiFi ESP32 và ELRS

Mục tiêu: chứng minh WiFi của ESP32 không làm giảm chất lượng đường điều khiển ELRS, và ngược lại.
Hai hệ cùng dùng dải 2,4 GHz. ELRS là đường điều khiển an toàn nên B3 phải đạt trước khi lắp cánh.

**An toàn.** Drone **không lắp cánh**. Công tắc arm (kênh 5) luôn ở vị trí disarm, ga ở mức thấp
nhất. Chỉ cắm hoặc rút ESP32 khỏi TELEM1 khi drone đã tắt nguồn.

**Chuẩn bị tay điều khiển (RadioMaster Pocket, EdgeTX).**

1. Telemetry: MDL → Telemetry → Discover new. Cần có các cảm biến:
   - `RQly`: LQ đường lên (tay điều khiển → RX), %. Chỉ số chính.
   - `1RSS`, `2RSS`: RSSI hai ăng-ten của RX, dBm.
   - `RSNR`: tỉ số tín hiệu trên nhiễu tại RX, dB.
   - `TQly`, `TRSS`: LQ và RSSI đường xuống.
2. Ghi log (cần thẻ microSD):
   - Đặt đồng hồ tay điều khiển theo giờ laptop: SYS → Radio Setup → Date, Time. Log của tay điều
     khiển được ghép với CSV của node theo thời gian.
   - MDL → PAGE tới trang **Special Functions** → một dòng trống (ví dụ `SF1`): công tắc **ON**
     (luôn ghi), chức năng **SD Logs**, chu kỳ **0.2** s, tick ô bật.
   - Không dùng công tắc đang gán cho kênh 5, 6, 7, 8 (arm, chế độ bay, RTL, dừng khẩn cấp).
   - Không gán SD Logs vào nút nhả (momentary): EdgeTX chỉ ghi khi đang giữ nút, mỗi lần nhấn được
     1–3 dòng (lỗi gặp ngày 18/12). Chọn ON, kiểm tra file log lớn dần (mỗi dòng khoảng 470 byte, 5 dòng/s: khoảng 140 KB mỗi phút).
   - Kiểm tra: SYS → SD Card → `LOGS` có file `.csv` (tên gồm tên model và ngày).
   - Lấy log: cắm Pocket vào laptop, chọn **USB Storage (SD)**, chép file trong thư mục `LOGS`.
   - Log ghi liên tục, nên ghi giấy giờ bắt đầu và kết thúc từng lần đo theo đồng hồ của Pocket.
3. Cố định công suất ELRS: SYS → Tools → ExpressLRS → TX Power **10 mW hoặc 25 mW**, Dynamic **Off**.
   Packet rate giữ như khi bay. Ở cự li gần với công suất cao, LQ luôn 100 % nên không thấy ảnh hưởng
   của nhiễu; công suất thấp làm lộ khác biệt. **Đặt lại công suất bay sau khi thử.**

**Bố trí.** Drone cố định trên bàn. Tay điều khiển cách drone khoảng 10 m, hoặc sau một bức tường.
Đánh dấu chỗ đứng để mọi lần đo cùng vị trí và cùng tư thế cầm. Laptop đặt cạnh tay điều khiển.

**Các lần đo.** A, B, A' mỗi lần 2 phút; C 10 phút (truyền nặng kéo dài). So sánh theo trung vị nên thời lượng khác nhau không ảnh hưởng. Bật ghi log từ đầu. Ghi giờ bắt đầu và tên trường hợp.

| Lần | Trường hợp | Cách làm |
|---|---|---|
| A | Không có ESP32 (gốc so sánh) | Tắt drone, rút ESP32 khỏi TELEM1, bật drone |
| B | ESP32 truyền bình thường | Tắt drone, cắm ESP32, bật drone. Laptop nối WiFi của ESP; chạy trạm, Mission Planner và node |
| C | ESP32 truyền nặng | Như B, nhưng Mission Planner ngắt kết nối; chạy `python -m sim.b3_tai_nang` từ thư mục repo (trạm chạy **không có** `-KhongWsl` để node đo mất gói) (tải toàn bộ tham số liên tục 10 phút, chỉ đọc, ghi `logs/b3_tai_nang_*.csv`). Không dùng autoclick: nút Refresh Params nằm cạnh Write Params và Reset to Default |
| A' | Lặp lại A | Kiểm tra kết quả không trôi theo thời gian (pin, người đi lại) |

Trong lần B và C, gạt hết cần và công tắc vài lần. Mở Mission Planner → Setup → Radio Calibration
và xác nhận các thanh kênh chạy mượt, không giật.

**Tiêu chí đạt (nhóm chốt 18/12/2026).** So B và C với trung vị **thấp hơn** của A và A' cùng cự li (A, A' đã lệch nhau tới 3 % / 4 dB):

| Chỉ số | Đạt khi |
|---|---|
| `RQly` trung vị | Thấp hơn mốc không quá 2 điểm |
| `1RSS`, `2RSS` trung vị | Thấp hơn mốc không quá 3 dB |
| `RSNR` trung vị | Thấp hơn mốc không quá 3 dB |
| Failsafe RC | Không lần nào; Mission Planner không hiện `Radio Failsafe` |
| Mất gói WiFi (CSV của node) | Dưới 1 % |

**Đọc kết quả.** Luôn đo cả A và A': độ lệch A–A' (cùng không có ESP) là dao động tự nhiên của
cách bố trí. Ngày 18/12 độ lệch này khoảng 3 dB / 3 %, bằng ngưỡng ở bảng trên, nên nhóm cân nhắc
chấm theo "không vượt độ lệch A–A' cộng 2 % / 3 dB". Cố định drone bằng băng keo để giảm dao động.
Phân tích: `python sim/b3_phan_tich.py "A 10m=<file>" "B 10m=<file>" ...`.

**Nếu không đạt**, xử lý theo thứ tự, sau mỗi bước đo lại B và C:

1. Tách ăng-ten ESP32 khỏi ăng-ten SuperD ít nhất 10 cm, đặt hai ăng-ten vuông góc.
2. Đổi kênh WiFi của ESP tại `http://192.168.2.1`; thử kênh 1, 6, 11, chọn kênh tốt nhất.
3. Tắt WiFi của module ELRS trên tay điều khiển nếu đang bật.

**Dữ liệu lưu lại** để phân tích và đưa vào báo cáo (Chương 6, phép đo M):

- File log EdgeTX trong `/LOGS/` (cắm Pocket vào máy, chọn USB Storage).
- CSV của node: `logs/ros2_giam_sat_*.csv` trong thư mục repo (theo `csv_dir` ở mục 5).
- Giờ bắt đầu từng lần A, B, C, A'; công suất ELRS, packet rate, khoảng cách, kênh WiFi đã dùng.

### 6.2. Quy trình B4: tầm WiFi ngoài trời

Mục tiêu: đo tỉ lệ mất gói của đường WiFi ESP32 theo khoảng cách, đến mốc 100 m (bán kính
geofence bay thử). Drone nằm yên trên mặt đất, chỉ laptop di chuyển.

**An toàn.** Drone **không lắp cánh**, công tắc arm luôn ở disarm. Bãi trống, được phép sử dụng,
luôn có một người đứng cạnh drone. TX Power ELRS đã đặt lại **mức bay** (không còn 25 mW của B3).

**Chuẩn bị.** Sạc đầy laptop (WSL và ROS 2 tốn pin), pin dự phòng cho drone. Dụng cụ đo khoảng
cách: thước dây, bước chân đã đo trước, hoặc ứng dụng bản đồ (sai số vài mét chấp nhận được).
Giấy ghi giờ bắt đầu và kết thúc từng mốc.

**Bố trí.**

- Drone đặt trên mặt đất, chỗ thoáng. Ghi hướng ăng-ten ESP32; không xoay drone suốt buổi đo.
  Đặt trên mặt đất là trường hợp xấu nhất: khi bay cao, tầm WiFi xa hơn, nên kết quả B4 là giới hạn dưới.
- Laptop cầm tay hoặc đặt trên ghế cao khoảng 1 m, mặt sau màn hình (nơi có ăng-ten WiFi) hướng về
  drone, giữ nguyên hướng ở mọi mốc.
- Đi theo một đường thẳng, không vật cản giữa laptop và drone. Ghi chú nếu có cây, xe, người chắn.

**Khởi động** (thư mục repo, như lần B của B3):

1. Bật drone. Laptop nối WiFi DroneBridge (`ipconfig`: IP `192.168.2.x`).
2. Tắt Mission Planner; chạy `.\tools\mp_relay_drone.ps1` (không có `-KhongWsl`).
3. Mở Mission Planner, Connect TCP `127.0.0.1` cổng `5780`.
4. Trong WSL chạy node theo mục 5, `csv_dir` là thư mục `logs` của repo.
5. Ở 2 m, xác nhận node đã nhận dữ liệu (log hiện chế độ bay). Ngoài trời GPS fix sau vài phút;
   khi đó dòng "Bo ban tin vi tri (0, 0)" của trạm tự hết.

**Các mốc đo.** Mỗi mốc đứng yên 2 phút. Trạm và node chạy liên tục, kể cả lúc di chuyển.

| Mốc | Cự li | Ghi chú |
|---|---|---|
| M0 | 2 m | Mốc gốc |
| M1 | 10 m | |
| M2 | 50 m | |
| M3 | 100 m | Bán kính geofence |
| M4 (tùy chọn) | 150 m hoặc đến khi mất liên kết | Biết dư tầm; node báo "Mất heartbeat" thì ghi cự li rồi quay lại |

Ở mỗi mốc ghi giờ bắt đầu, kết thúc, vật cản, và xem trạm có in `Mat du lieu tu drone` không.
Tùy chọn: gạt công tắc SD Logs trên Pocket ở mỗi mốc để kiểm tra ELRS ở công suất bay.

**Tiêu chí đạt (nhóm chốt 18/12/2026)**, lấy từ CSV của node:

| Chỉ số | Đạt khi |
|---|---|
| Tỉ lệ mất gói ở 10 m và 50 m | Dưới 1 % |
| Tỉ lệ mất gói ở 100 m | Dưới 5 % |
| Tuổi heartbeat lớn nhất ở mọi mốc ≤ 100 m | Dưới 3 s (node không báo "mất liên kết") |

Mất WiFi không ảnh hưởng an toàn bay: drone vẫn theo RC, và FC đang `FS_GCS_ENABLE=0` (bản 4.7.2).
B4 chỉ xác định tầm giám sát.

**Dữ liệu lưu lại** để đưa vào báo cáo (Chương 6, phép đo M):

- CSV của node: `logs/ros2_giam_sat_*.csv` mới nhất trong thư mục repo.
- Giờ bắt đầu, kết thúc từng mốc M0–M4; ghi chú vật cản, thời tiết, hướng ăng-ten.
- Log SD của Pocket nếu có đo thêm ELRS; TX Power ELRS đã dùng.
