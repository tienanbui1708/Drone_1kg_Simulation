-- Tha tai bang cong tac tren tay dieu khien (ArduPilot Lua, can SCR_ENABLE = 1)
-- RC7 > 1700 us: dat SERVO5 = 1900 us (mo khoa tha tai) trong 5 s
-- RC7 < 1300 us: san sang cho lan tha tiep theo
-- Mission tu dong (T1.5) dung lenh DO_SET_SERVO 5 1900, khong can script nay.

local SERVO_IDX = 4      -- SERVO5 (chi so tinh tu 0)
local RC_CH = 7
local PWM_THA = 1900
local GIU_MS = 5000
local da_tha = false

function update()
  local pwm = rc:get_pwm(RC_CH)
  if pwm and pwm > 1700 and not da_tha then
    SRV_Channels:set_output_pwm_chan_timeout(SERVO_IDX, PWM_THA, GIU_MS)
    gcs:send_text(6, "THA TAI: SERVO5=1900")
    da_tha = true
  elseif pwm and pwm < 1300 and da_tha then
    da_tha = false
  end
  return update, 100
end

gcs:send_text(6, "tha_tai.lua: RC7 de tha tai")
return update, 1000
