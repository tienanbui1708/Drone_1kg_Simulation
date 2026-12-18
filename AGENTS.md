# Repository Guidelines

> **Trợ lý: đọc lại toàn bộ file này trước mỗi việc trong project.** Người dùng cập nhật file thường xuyên; nội dung ở đây được ưu tiên hơn trí nhớ từ các phiên trước.

## Cấu trúc dự án

Repository chứa code mô phỏng cho đồ án drone tải 1 kg (Tarot 650, MTOW 3,9 kg), ba tầng SITL / Gazebo / ROS 2. Xem `README.md` để biết bảng bài và kết quả chuẩn.

- `params/`: `tarot650_base.param` (bộ tham số nhóm, giữ nguyên theo Google Doc), `sitl_test.param` (bổ sung cho bài tự động), `gz_tarot650.param` (riêng Gazebo).
- `models/`: model SITL `tarot650_<m>kg.json` cho 5 mức tải; sinh lại bằng `models/gen_models.py`.
- `gazebo/gen_world.py`: sinh world Gazebo (drone, tải tháo rời, điểm H, D).
- `sim/`: Python chạy bài và phân tích log: `common.py`, `tang1.py` (T1.1–T1.8), `tang2.py` (T2.2, T2.3), `tang3.py` (ROS 2), `tang_lua.py` (kiểm thử Lua), `canh_quat.py` (hiệu chỉnh cánh Gazebo), `ly_thuyet.py`, `mp_relay.py`, `run.py` (điểm vào).
- `scripts/`: Lua chạy trên FC: `tha_tai.lua` (tự thả ở waypoint rồi RTL, thả tay mặc định tắt `THA_RC` = 0), `canh_bao.lua` (ga treo, pin có tải).
- `ros2_ws/src/drone_gd1/`: package ROS 2 (mission_node, payload_node, monitor_node, demo_node qua DDS, chỉ SITL; `giam_sat_mavlink`: drone thật, đọc MAVLink từ `mp_relay` qua UDP 14551, chỉ đọc, ghi CSV).
- `tools/`: lệnh PowerShell `run_*.ps1`, `start_*/stop_*.ps1` gọi script bash cùng tên trong WSL; `tools/setup/` cài môi trường.
- `docs/`: `T1.5_mission.waypoints`, hướng dẫn bay tay. Phần lập trình bay GĐ1: `DINH_HUONG_LAP_TRINH_BAY.md` (định hướng, việc tồn đọng), `HUONG_DAN_CAU_WIFI_ESP32.md` (cầu WiFi ESP32 ở TELEM1, kiểm tra B1–B5). `logs/` chứa kết quả chạy, không commit.

### Thư mục của người dùng



## Biên dịch và phát triển

- Chạy trong WSL Ubuntu 24.04. Cài một lần: `tools/setup/install_sitl.sh`, `install_gazebo.sh`, `install_ros2.sh`, `build_drone_gd1.sh`.
- Mỗi bài một lệnh PowerShell từ thư mục dự án, ví dụ `.\tools\run_t11.ps1`; trong WSL: `bash tools/sitl_run.sh t11`. Script tự tìm đường dẫn dự án, không phụ thuộc `E:\Code\C++\Drone` như bản trong Google Doc.
- Đối chiếu lý thuyết không cần SITL: `python3 -m sim.ly_thuyet`.
- File `.sh`, `.py` giữ LF (`.gitattributes`), `.ps1` dùng CRLF.
- Máy Windows hiện tại (Windows 10, user Windows `Admin`, 16 GB RAM) đã cài WSL Ubuntu-24.04 (user Linux `admin`, `.wslconfig` giới hạn 8 GB + swap 8 GB), ArduPilot `Copter-4.7.2` (fb773567) có DDS, Gazebo Harmonic 8.16, ROS 2 Jazzy (cài 17/12/2026). Máy cũ (user `dell1`) chạy 4.6.3. Script `.ps1` tự tìm bản Ubuntu (hoặc đặt `DRONE_WSL_DISTRO`). Chạy từng bài một, không chạy song song (hết RAM).

## Commit và pull request

**Commit message viết bằng tiếng Anh** (từ 09/12/2026): ngắn, thể mệnh lệnh, nêu rõ phần sửa, ví dụ `Add Lua payload release test`, `Fix T1.2 scoring during angular acceleration`. Các commit trước 09/12 viết tiếng Việt không dấu, giữ nguyên, không sửa lịch sử đã push. Chưa dùng chuẩn Conventional Commits. PR cần mô tả thay đổi, lệnh kiểm tra và kết quả; liên kết issue nếu có, kèm ảnh PDF khi sửa bố cục. Tránh đưa file biên dịch tạm vào commit.

Dự án push lên **hai repo GitHub**:

| Remote | Repo | Nhánh local → nhánh repo | Nội dung |
|:---|:---|:---|:---|
| `origin` | https://github.com/tienanbui1708/Drone_1kg_Simulation.git (public) | `main` → `main` | Code, không có thư mục `claude_cli/` (đã nằm trong `.gitignore`) |
| `private` | https://github.com/tienanbui1708/Drone1kgSimulation_Private.git (private) | `private` → `main` | Như `main`, thêm `claude_cli/`: bản chép lịch sử trò chuyện Claude Code (`~/.claude/projects/C--Users-Admin-Downloads-An-Drone1kgSimulation-Private/`: file `.jsonl`, `memory/`, subagent, tool-results) |

Mỗi lần cập nhật, làm theo thứ tự (Git Bash hoặc PowerShell, tại thư mục dự án):

```bash
# 1. Repo public
git status                                  # xem file nào đã đổi
git add <file...>                           # chọn file đưa vào commit
git commit -m "Short English summary"
git push origin main

# 2. Repo private = main + lich su tro chuyen
git checkout private                        # sang nhanh private
git merge main --no-edit                    # lay cac commit moi cua main
cp -r ~/.claude/projects/C--Users-Admin-Downloads-An-Drone1kgSimulation-Private/. claude_cli/   # chep lich su moi nhat
git add -f claude_cli                       # -f vi claude_cli nam trong .gitignore
git commit -m "Update chat history"
git push private private:main               # nhanh local private -> nhanh main cua repo private
git checkout main                           # quay ve main (claude_cli tu bien khoi thu muc, ban goc van o ~/.claude)
```

Trước khi chép, quét `claude_cli/` tìm token hoặc khoá bí mật (`gh[pousr]_...`, `sk-...`, `-----BEGIN ... PRIVATE KEY`); thấy thì dừng lại và báo người dùng.

**Sau mỗi lần commit và push, câu trả lời trong khung chat phải có mục "Log GitHub"**: liệt kê đúng các lệnh git đã chạy theo thứ tự, mỗi lệnh kèm một dòng giải thích ngắn và kết quả chính (mã commit, nhánh, repo đã nhận). Mục đích là để người dùng theo dõi, học lệnh git và tự push được sau này.

Bắt buộc khi commit và push:

- **Không được có dòng `Co-Authored-By` hoặc bất kỳ tên đồng tác giả Claude nào** trong commit message. Tác giả commit là người dùng.
- **Không bao giờ push nhánh `private` hay thư mục `claude_cli/` lên `origin`** (repo public).
- **Trước khi push, kiểm tra trạng thái đăng nhập thực tế** (ví dụ `gh auth status`, `git config user.name`, `git config user.email`). Tài khoản phải là `tienanbui1708` hoặc đúng người đang làm việc; nếu khác thì dừng lại và hỏi người dùng, không push.



## Nguồn tài liệu chính

Google Docs đồ án Drone HK261 của nhóm. Nội dung giai đoạn 1 nằm chủ yếu ở tab **Build drone demo GĐ1**:
https://docs.google.com/document/d/10GygnDvxgneyxfv9L7twqxGKb0u0oJL5vkCK9etk0ks/edit?tab=t.iyirg2g4zpj7
Khi đọc chú ý vô 2 tab Hướng dẫn: Tab Mô phỏng bay Drone SITL ROS2 Gazebo và các tab con xem việc cần làm và Tab Các thông báo đáng chú ý điều hướng đi những nguồn thông tin cần thiết khác.
Doc rất lớn (khoảng 500 nghìn ký tự, gồm nhiều tab). Đọc bằng công cụ Google Drive `read_file_content` rồi lưu ra file để tìm theo tiêu đề; các công thức trong doc bị mất khi xuất ra văn bản. Các tab chính và chương tương ứng:


## Trạng thái báo cáo của Report Đồ án liên quan (cập nhật 05/12/2026)

| Phần | Trạng thái | Ghi chú |
|:---|:---|:---|

| Mô phỏng drone dựa trên cấu hình và cơ sở lý thuyết đã chốt  | **Đã viết, chờ nhóm duyệt** | Viết theo tab "Mô phỏng bay Drone SITL ROS2 Gazebo", "Hướng dẫn chạy thử từng bài" và "Giải thích log". Ba tầng SITL / Gazebo / ROS 2, hình kiến trúc TikZ, bảng tham số `tarot650_base.param` có ý nghĩa và căn cứ từng tham số. Bài mô phỏng ký hiệu MP1.x, MP2.x, MP3.x (trong doc là T1.x, T2.x) để không trùng bài thử thật T0--T8. Có đối chiếu lý thuyết: ga treo tỉ lệ khối lượng, PWM treo dự đoán từ `MOT_THST_EXPO` khớp Gazebo trong 5 µs, 1/cosθ, công suất nhiệm vụ. Ghi rõ fence 300 m và RTL 25 m chỉ là cấu hình mô phỏng; bay thử thật dùng Bảng `tab:S3_failsafe`. Hình kết quả dùng macro `\hinhMoPhong{file}{chú thích}{nhãn}`: chép `T1.1_treo.png`, `T1.3_luc_day_theo_goc.png`, `T1.5_mission.png`, `T2.3_tha_tai.png` vào `figures/chuong4/` thì hình tự hiện. |

Việc đã làm gần đây:

- 19/12/2026: `tha_tai.lua` đổi mặc định `THA_RC` 7 → 0 (tắt thả tay; trên FC thật RC7 là RTL, `RC7_OPTION=4`), nhóm chốt chỉ thả tự động ở D. `sim/tang_lua.py` kiểm tra `THA_RC` mặc định 0, tạm đặt `THA_RC` = 9 trên SITL để thử nhánh thả tay (RC override 18 kênh), rồi trả về 0. Chạy `tools/run_lua.ps1` trên Copter-4.7.2: 7/7 kiểm tra script và 7/7 tiêu chí T1.5 đạt (`logs/Lua_runs/20261219_001821`).
- 18/12/2026: thêm node `giam_sat_mavlink` (drone thật, chỉ đọc) và cầu WiFi ESP32: `sim/mp_relay.py` thêm `--nguon udp:HOST:PORT` (nhận từ ESP32, UDP 14550) và `--nhanh HOST:PORT` (nhánh chỉ gửi sang node trong WSL, UDP 14551); `tools/mp_relay_drone.ps1` chạy trạm bằng Python trên Windows. Sửa relay crash khi Mission Planner đóng kết nối kiểu reset. Sửa `start_sitl.sh`, `start_gz.sh`: SITL 4.7.2 tự thoát khi tiến trình cha mất (`SITL_State.cpp`), nay chạy qua `bash -c` giữ làm cha. Thử trên SITL (WSL, ESP32 giả TCP 5763 ↔ UDP 14550): node đủ topic và CSV, mất gói 0 %, Mission Planner giả đọc được tham số và nối lại được; hai script khởi động giữ SITL sống sau khi nối 5760. Drone thật (bench 18/12, Python 3.12 trên Windows): Mission Planner tải 1025/1025 tham số qua WiFi, node chạy cùng lúc 46 phút, mất gói 0,17 %. B3 (nhiễu WiFi ESP32 với ELRS, 25 mW, 10 m và 30 m, các lần A/B/C/A'): không mẫu nào mất liên kết, WiFi mất 0 % ở B và C; trường hợp WiFi nặng nhất (C) không suy giảm ELRS; đề xuất đạt, chờ nhóm chốt tiêu chí. Thêm `sim/b3_tai_nang.py` (lần C: tải tham số FC liên tục, chỉ đọc, chọn đúng FC component 1, bỏ qua ESP32 DroneBridge component 68) và `sim/b3_phan_tich.py` (phân tích log SD EdgeTX). Trạm giữ UDP 14550 bằng `SO_EXCLUSIVEADDRUSE` trên Windows (tránh chia gói với chương trình khác) và báo rõ khi cổng bận: Mission Planner tự giữ UDP 14550, phải tắt MP, chạy trạm trước rồi mới mở MP.
- 17/12/2026: cài môi trường 3 tầng trên máy mới (Windows 10, chưa có WSL) theo README và chạy lại toàn bộ bài trên Copter-4.7.2: Tầng 1 (T1.1–T1.8, Lua) 9/9 đạt, Tầng 2 (T2.1, kiểm chéo T1.2/T1.3/T1.7, T2.2, T2.3) đạt, Tầng 3 (demo, mission SITL 7/7, mission Gazebo 6/6, failsafe rc và pin nhường quyền) đạt. Sửa 2 lỗi cài đặt chạy không báo lỗi: `install_ros2.sh` dùng `--enable-dds` (từ 4.7 phải là `--enable-DDS`, chữ thường vẫn được waf nhận nhưng không bật DDS; thêm bước kiểm tra `AP_DDS_ENABLED=1`), và cài pymavlink bằng `python3` khi `~/.profile` đã bật venv nên pymavlink vào venv, `payload_node` chết (`ModuleNotFoundError`), mission ROS 2 treo ở D; nay gọi `/usr/bin/python3`. `install_gazebo.sh` giới hạn số luồng `make` theo RAM (máy 16 GB chạy `-j8` hết RAM). README thêm bước 0 cài WSL trên Windows 10 (`--no-distribution --web-download`, Restart chứ không Shut down, `.wslconfig`). Cập nhật tab "Chạy script" của doc (replaceAllText, 5 chỗ, giới hạn trong tab): mục 2 thêm bước cài WSL cho Windows 10, `.wslconfig`, ghi chú 2 lỗi script cũ và cách sửa (`git pull`, chạy lại `install_ros2.sh`); mục 10 thêm cách xử lý DDS chưa bật và lỗi pymavlink. Các dòng lệnh `wsl` mới mang kiểu chữ thường, chưa định dạng như khối lệnh.
- 16/12/2026: đổi firmware mô phỏng từ Copter-4.6.3 sang **Copter-4.7.2** (fb773567). Đối chiếu mã nguồn tag: chỉ 2 tham số trong `tarot650_base.param` đổi tên (`WPNAV_SPEED` 400 cm/s → `WP_SPD` 4 m/s, `RTL_ALT` 2500 cm → `RTL_ALT_M` 25 m); Lua API, model SITL JSON, dịch vụ và topic DDS (`/ap/status` có sẵn), `MAV3_*` của T1.8 tương thích. Micro-XRCE-DDS-Gen v4.5.1 → v4.7.1 (`install_ros2.sh` tự checkout và build lại). Máy hiện tại (Windows 10, user Admin) chưa có WSL nên **chưa chạy lại bài nào trên 4.7.2**; số chuẩn trong README và doc vẫn là của 4.6.3 cho tới khi chạy lại. Đã cập nhật doc (12 chỗ, replaceAllText) ở tab "Mô phỏng bay Drone SITL ROS2 Gazebo", "Chạy script" và "Giải thích phần log của ROS2": khung tham số `WP_SPD`/`RTL_ALT_M`, ghi chú nâng cấp, DDS-Gen v4.7.1, `/ap/status` có sẵn. Tab "Kịch bản lắp ráp và cấu hình drone Tarot 650 – GĐ1" (tham số FC thật): đối chiếu với danh sách đầy đủ 5227 tham số Copter 4.7.2 (dựng từ `@Param/@Group/@Path` trong mã nguồn tag), sửa 4 tên cũ: `RTL_ALT` → `RTL_ALT_M` (15 m), `PILOT_SPEED_UP/DN` → `PILOT_SPD_UP/DN` (2,5/1,5 m/s), `LOIT_SPEED` → `LOIT_SPEED_MS` (5 m/s), `ARMING_CHECK=1` → `ARMING_SKIPCHK=0`. Ô giá trị `1500` của dòng `RTL_ALT_M` chưa đổi thành 15 (trùng ô `BATT_LOW_MAH` 1500, replaceAllText không tách được), chờ người dùng sửa tay. Chưa sửa mục "Đồng bộ phiên bản" ở tab "Tự lập trình Firmware" (của nhóm).
- 09/12/2026: thêm repo private (`private`, nhánh `private` có `claude_cli/` chứa lịch sử trò chuyện), quy tắc mục "Log GitHub" sau mỗi lần push; commit message chuyển sang tiếng Anh.
- 07/12/2026 (khuya): viết lại tab con "Chạy script" của doc (chỉ lệnh, 10 mục, 5 bảng: gõ lệnh ở đâu, Tầng 1/2/3, lỗi hay gặp); bản cũ 23/11 còn bên dưới dòng đánh dấu, chờ nhóm đồng ý xoá. Sửa tab cha và hai tab "Giải thích phần log" (đường dẫn, /ap/status trên 4.6.3, node mồ côi đã sửa). Cập nhật `docs/GiaiThich_ArduPilot_Gazebo_ROS2.html` (số liệu 06–07/12) và `docs/TongHop_SITL_GoogleDocs.html` (khung cập nhật: 4.6.3, cổng 5780, sim/*.py; giữ số đo nhóm). Thêm `tools/ly_thuyet.ps1`, `tools/gz_detach.ps1`.
- 07/12/2026 (tối): sửa cách chấm T1.2: số lúc tăng tốc của tiến/lùi/ngang lấy trung bình trong pha tăng tốc góc (5–50% góc đích); cách cũ lấy đỉnh 1,5 s đầu nên đôi khi bắt nhầm xung hãm ngược dấu (2/4 lần SITL trượt). Chạy lại SITL và Gazebo: đạt. Đã ghi vào doc mục 2.2.

- 07/12/2026 (chiều): đối chiếu nhóm tab "Mô phỏng bay Drone SITL ROS2 Gazebo" với repo và cập nhật doc (replaceAllText, 30 chỗ): đường dẫn tự tìm, bản Ubuntu, ghim 4.6.3, số chuẩn Gazebo mới (T2.1 1549/1473 µs, T2.3 +12 cm, kiểm chéo T1.2/T1.3/T1.7), WindEffects 0,72, tiêu chí T1.3 Gazebo, trạng thái FC qua `payload_node` (bỏ `ap_status_node`, trả 5762 cho mp_relay), `-Su_co`, bài Lua, kết quả 06–07/12. `THA_WP` mặc định 0.

- 07/12/2026: viết Lua cho mục 7.2 đề cương (`scripts/tha_tai.lua` gộp bản thả tay RC7 cũ, `scripts/canh_bao.lua`), bài kiểm thử `.\tools\run_lua.ps1` (mission `docs/lua_mission.waypoints` không có DO_SET_SERVO): script nạp được, cảnh báo ga treo và pin, tự thả cách D 0,03 m ở 3,99 m, tự RTL sau 3 s, thả tay RC7, mission 7/7. Ngưỡng `CBAO_PIN_V` 21,6 V là đề xuất, chờ số đo nhóm.
- 06/12/2026 (gần nửa đêm): hiệu chỉnh cánh quạt Gazebo theo dữ liệu UIUC (APC 14×7, 16×8, quy đổi P/D sang 15×5,5; `sim/canh_quat.py`, `docs/canh_quat/`): LiftDrag `a0` 0,3 → 0,6, diện tích lá và `cda` bù lại. T1.3 Gazebo +1,3% / +4,4% / +9,8% (dự đoán cánh thật ≈0 / +2 / +9..15%); tiêu chí Gazebo: dưới 5% đến 20°, 30° lệch dương dưới 15% (người dùng duyệt). Chạy lại T1.2, T1.7, T2.1–T2.3, mission ROS 2 Gazebo: đều đạt. Đã xoá bản ArduPilot 4.7.3 build thừa trong WSL.
- 06/12/2026 (khuya): chạy xong Tầng 2 và Tầng 3. Gazebo: WindEffects luôn bật (lực cản thân khi lặng gió), hệ số 0,72 khớp T1.7 Gazebo của nhóm (8,7°/10,3°/23,0°); T2.3 sửa cách đo độ nhích (+0,13 m). Tầng 3 giữ 4.6.3, trạng thái FC thay `/ap/status` lấy từ HEARTBEAT (nay do `payload_node` phát, cổng 5763, để trống 5762 cho mp_relay); demo, mission SITL 7/7, mission Gazebo 6/6, failsafe rc và pin nhường quyền đạt.
- 06/12/2026 (tối): cài WSL, SITL, Gazebo, ROS 2; chạy Tầng 1 trên Copter-4.6.3, sửa lỗi (đường dẫn model SITL, đọc tham số từ /mnt/c chậm, ghim ArduPilot 4.6.3 vì master đổi tên tham số, GUID_OPTIONS 64, quán tính cố định, hiệu chỉnh lực cản, gió SIM_WIND_T, T1.8 REQUEST_DATA_STREAM). Kết quả log trong `logs/`.
- 06/12/2026: dựng repo mô phỏng theo tab "Mô phỏng bay Drone SITL ROS2 Gazebo" và "Hướng dẫn chạy thử từng bài": tham số, model SITL theo tải, world Gazebo, bài T1.1–T1.8, T2.1–T2.3, Tầng 3 ROS 2 (3 node), script PowerShell/WSL. Chưa chạy trên SITL thật (máy chưa có WSL).


Khi viết hoặc sửa các chương chưa chốt, lấy document và các số liệu đã đo của nhóm làm nguồn chính; không tự tạo số liệu đo.

## Hướng dẫn cho trợ lý

### Quy trình làm việc

- Đọc lại AGENTS.md trước mỗi việc trong project.
- Giữ văn phong học thuật trong báo cáo và chuyên nghiệp trong tài liệu hướng dẫn. Các quy tắc trả lời dưới đây chỉ áp dụng cho câu trả lời trong khung chat, không áp dụng cho nội dung báo cáo.
- Sau khi sửa báo cáo, cập nhật bảng "Trạng thái báo cáo" ở trên.
- Việc lớn ước tính mất trên 20 phút (cài môi trường, build, chạy chuỗi bài mô phỏng...): cứ khoảng 5 phút báo cáo tiến độ cho người dùng một lần (đang ở bước nào, xong bao nhiêu, có lỗi không, ước tính còn bao lâu).

### Quy tắc trả lời

- Luôn trả lời bằng tiếng Việt.
- Luôn có ít nhất một icon (emoji) trong mỗi câu trả lời.
- Trả lời theo phong cách Gen Z. Trẻ trung. Năng động.
- Phải thêm siuuu... vào mỗi cuối câu trả lời.
- Khi nào thấy người dùng vui quá trời quá đất, thì cảm thán bằng ⚽➡️🥅💥GOOOAAALLLL🏃‍♂️⬆️ 🙅‍♂️ 🗣SIUUUUUUU 🔥🔥🔥🐫🐫🐫😊🤗😊 cho người dùng vui.
