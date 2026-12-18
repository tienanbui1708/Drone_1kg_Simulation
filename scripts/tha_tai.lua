-- tha_tai.lua: tu tha tai o waypoint chi dinh roi tu RTL (Tarot 650 GD1, tai 1 kg)
--
-- Cach dung tren Pixhawk that: chep file vao APM/scripts tren the SD, SCR_ENABLE = 1, khoi dong lai FC.
-- Mission chi can bay toi diem tha o do cao tha (khong can lenh DO_SET_SERVO): khi drone dang AUTO,
-- da toi waypoint so THA_WP (cach diem do <= THA_BAN_KINH m, lech do cao <= 0,5 m, da dung ha:
-- van toc dung < 0,3 m/s), script mo servo
-- THA_SERVO len THA_PWM, cho THA_CHO giay cho tai roi khoi moc, roi chuyen RTL.
-- Tha tay (mac dinh TAT, THA_RC = 0; RC5-8 tren FC that da co chuc nang, RC7 la RTL):
-- dat THA_RC = kenh RC trong (9-16), gat cong tac len > 1700 us thi mo moc THA_GIU_MS ms, ha < 1300 us de
-- san sang lan tha sau (giu tinh nang cua ban tha_tai.lua truoc).
-- Cac tham so THA_* do script tao, chinh duoc trong Mission Planner (Full Parameter List).

local KEY = 72                -- khoa bang tham so, khong trung script khac
local MODE_AUTO, MODE_RTL = 3, 6
local CHU_KY_MS = 100

assert(param:add_table(KEY, "THA_", 7), "THA_: khong tao duoc bang tham so")
assert(param:add_param(KEY, 1, "WP", 0), "THA_WP")            -- so thu tu waypoint tha (0 = tat, mac dinh)
assert(param:add_param(KEY, 2, "SERVO", 5), "THA_SERVO")      -- kenh servo moc tha (SERVOn)
assert(param:add_param(KEY, 3, "PWM", 1900), "THA_PWM")       -- PWM mo moc
assert(param:add_param(KEY, 4, "CHO", 3), "THA_CHO")          -- giay cho sau khi tha roi moi RTL
assert(param:add_param(KEY, 5, "BAN_KINH", 1.5), "THA_BAN_KINH")  -- m, sai so ngang cho phep
assert(param:add_param(KEY, 6, "GIU_MS", 5000), "THA_GIU_MS")  -- ms giu PWM mo moc
assert(param:add_param(KEY, 7, "RC", 0), "THA_RC")             -- kenh RC cong tac tha tay (0 = tat, mac dinh)

local P_WP = Parameter("THA_WP")
local P_SERVO = Parameter("THA_SERVO")
local P_PWM = Parameter("THA_PWM")
local P_CHO = Parameter("THA_CHO")
local P_BK = Parameter("THA_BAN_KINH")
local P_GIU = Parameter("THA_GIU_MS")
local P_RC = Parameter("THA_RC")

local da_tha = false
local t_tha = nil
local da_rtl = false

local function vi_tri_wp(i)
  local it = mission:get_item(i)
  if not it then
    return nil
  end
  local loc = Location()
  loc:lat(it:x())
  loc:lng(it:y())
  return loc, it:z()
end

local function mo_moc()
  SRV_Channels:set_output_pwm_chan_timeout(math.floor(P_SERVO:get()) - 1, math.floor(P_PWM:get()),
                                           math.floor(P_GIU:get()))
end

local tha_tay = false
local function cong_tac_rc()
  local ch = math.floor(P_RC:get())
  if ch <= 0 then
    return
  end
  local pwm = rc:get_pwm(ch)
  if pwm and pwm > 1700 and not tha_tay then
    mo_moc()
    tha_tay = true
    gcs:send_text(5, string.format("Lua: tha tai bang cong tac RC%d", ch))
  elseif pwm and pwm < 1300 then
    tha_tay = false
  end
end

local function update()
  cong_tac_rc()
  if not arming:is_armed() then
    da_tha, t_tha, da_rtl = false, nil, false   -- moi chuyen bay moi tha lai tu dau
    return update, 500
  end
  local wp = math.floor(P_WP:get())
  if wp <= 0 then
    return update, 1000
  end

  if not da_tha then
    if vehicle:get_mode() ~= MODE_AUTO or mission:get_current_nav_index() < wp then
      return update, CHU_KY_MS
    end
    local dich, cao_dich = vi_tri_wp(wp)
    local here = ahrs:get_location()
    local d_xuong = ahrs:get_relative_position_D_home()
    if not (dich and here and d_xuong) then
      return update, CHU_KY_MS
    end
    local ngang = here:get_distance(dich)
    local cao = -d_xuong
    local v = ahrs:get_velocity_NED()
    local dung_yen = v ~= nil and math.abs(v:z()) < 0.3
    if ngang <= P_BK:get() and math.abs(cao - cao_dich) <= 0.5 and dung_yen then
      mo_moc()
      da_tha, t_tha = true, millis()
      gcs:send_text(5, string.format("Lua: tha tai o WP%d, cach %.1f m, cao %.1f m", wp, ngang, cao))
    end
    return update, CHU_KY_MS
  end

  if not da_rtl and (millis() - t_tha):tofloat() >= P_CHO:get() * 1000 then
    da_rtl = true
    if vehicle:set_mode(MODE_RTL) then
      gcs:send_text(5, "Lua: da tha xong, chuyen RTL")
    else
      gcs:send_text(3, "Lua: khong chuyen duoc RTL")
    end
  end
  return update, CHU_KY_MS
end

gcs:send_text(6, "Lua tha_tai.lua: san sang")
return update, 1000
