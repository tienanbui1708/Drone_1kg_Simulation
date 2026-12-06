# Hướng dẫn bay tay trên SITL bằng Mission Planner

## 1. Bật SITL

```powershell
.\tools\start_sitl.ps1      # SITL Tarot 650 3,9 kg (có tải 1 kg)
```

SITL chạy trong WSL; cổng 127.0.0.1:5760 trên Windows được WSL chuyển tiếp vào SITL. Tham số đổi trong Mission Planner được lưu vào `~/sitl_live/eeprom.bin` và còn nguyên ở lần bật sau.

## 2. Nối Mission Planner

1. Góc trên bên phải: chọn kiểu kết nối **TCP** (ô cạnh nút CONNECT).
2. Bấm **CONNECT**. "Remote host": `127.0.0.1`. "Remote Port": `5760`.
3. Lần đầu Mission Planner tải toàn bộ tham số (10–30 giây); đồng ý nếu được hỏi tải metadata.

Sau khi nối: bản đồ ở tòa B1, Bách khoa CS1 (10,7726003; 106,6597995), pin 6S khoảng 25 V. Mất 30–40 giây để GPS fix 3D và EKF sẵn sàng.

## 3. Bay thử GUIDED

1. Tab **Actions** (dưới HUD): chọn **GUIDED**, **Set Mode**.
2. **Arm/Disarm**.
3. Chuột phải trên bản đồ → **Takeoff**, nhập 20 m.
4. Chuột phải vào một điểm → **Fly to Here**.
5. Hạ cánh: chế độ **LAND** hoặc **RTL**. Geofence 300 m: bay ra quá 300 m drone tự RTL.

## 4. Mission chuẩn T1.5

Tab **PLAN** → **Load File** → `docs\T1.5_mission.waypoints` → **Write**. Tab **DATA**: chọn **AUTO** rồi Arm (`AUTO_OPTIONS = 3` cho phép Arm và cất cánh trong AUTO). Drone cất cánh 25 m, bay tới D cách H 250 m về phía Bắc, hạ xuống 4 m, thả tải (SERVO5 = 1900 µs), chờ 3 s, lên lại 25 m, RTL.

## 5. Thử failsafe bằng tay

Đổi tham số trong **Config → Full Parameter List** rồi **Write Params** khi drone đang bay:

| Sự cố | Cách gây | Phản ứng đúng |
|:---|:---|:---|
| Mất RC | `SIM_RC_FAIL = 1` | RTL |
| Pin yếu | `BATT_LOW_VOLT` cao hơn điện áp đang thấy (chờ 10 s) | RTL |
| Pin cạn | `BATT_CRT_VOLT` cao hơn điện áp đang thấy | LAND |
| Ra ngoài fence | Bay ra 100 m rồi đặt `FENCE_RADIUS = 60` | RTL |
| Vượt trần fence | Đang bay 20 m thì đặt `FENCE_ALT_MAX = 15` | RTL |

Đổi `FENCE_RADIUS` khi drone đang ở ngoài vòng mới gây vi phạm; nếu drone ở trong vòng, nó chỉ bị chặn lại khi bay ra.

**Đặt lại giá trị gốc trước khi tắt** (`SIM_RC_FAIL 0`, `BATT_LOW_VOLT 21.0`, `BATT_CRT_VOLT 20.4`, `FENCE_RADIUS 300`, `FENCE_ALT_MAX 30`), vì tham số được lưu và lần sau bay sẽ bị RTL bất ngờ.

## 6. Tắt máy

- Hạ cánh và disarm trước khi tắt máy để log đóng đầy đủ.
- Mở máy lại SITL không tự chạy: `.\tools\start_sitl.ps1` rồi Connect như trên.
- `.\tools\stop_sitl.ps1` khi muốn tắt SITL lúc máy vẫn mở (giải phóng RAM, reset drone). Muốn xóa tham số đã đổi: xóa `~/sitl_live/eeprom.bin` trong Ubuntu rồi bật lại.

## 7. Bay tay trong Gazebo

```powershell
.\tools\start_gz.ps1              # có tải 1 kg (3,9 kg)
.\tools\start_gz.ps1 -KhongTai    # 2,9 kg
```

Đợi khoảng 15 giây cho cửa sổ Gazebo, nối Mission Planner cổng 5760 và bay như trên. Điểm D là vòng tròn màu cam cách H 250 m về phía Bắc. Thả tải bằng tay: trong Ubuntu chạy `bash tools/gz_detach.sh`. Camera bám drone: `.\tools\gz_cam.ps1`. Bay xong: hạ cánh, Disconnect, `.\tools\stop_gz.ps1` (bấm X đóng cửa sổ Gazebo là chưa đủ, SITL vẫn giữ cổng 5760).
