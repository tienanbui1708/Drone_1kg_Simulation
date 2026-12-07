-- canh_bao.lua: canh bao cho nhiem vu cho tai (Tarot 650 GD1)
--   1. Ga treo MOT_THST_HOVER > CBAO_GA_MAX (0,6): dau hieu tai qua nang so voi luc day.
--   2. Pin theo ap co tai: dang bay, dong > CBAO_PIN_A ma ap pin < CBAO_PIN_V thi canh bao som,
--      truoc nguong failsafe BATT_LOW_VOLT (21,0 V = 3,5 V/cell khi co tai).
-- Canh bao gui len Mission Planner (tab Messages, HUD) va lap lai moi CBAO_LAP giay khi con dung.
-- Chep vao APM/scripts tren the SD, SCR_ENABLE = 1, khoi dong lai FC.

local KEY = 73
assert(param:add_table(KEY, "CBAO_", 4), "CBAO_: khong tao duoc bang tham so")
assert(param:add_param(KEY, 1, "GA_MAX", 0.6), "CBAO_GA_MAX")
assert(param:add_param(KEY, 2, "PIN_V", 21.6), "CBAO_PIN_V")  -- V, 3,6 V/cell (6S): som hon 21,0 V
assert(param:add_param(KEY, 3, "PIN_A", 5), "CBAO_PIN_A")     -- A, dong toi thieu coi la dang co tai
assert(param:add_param(KEY, 4, "LAP", 30), "CBAO_LAP")        -- giay giua hai lan nhac lai

local P_GA = Parameter("CBAO_GA_MAX")
local P_PV = Parameter("CBAO_PIN_V")
local P_PA = Parameter("CBAO_PIN_A")
local P_LAP = Parameter("CBAO_LAP")
local P_HOVER = Parameter("MOT_THST_HOVER")

local lan_cuoi = {}   -- ma canh bao -> millis lan gui truoc

local function bao(ma, dung, muc, text)
  if not dung then
    lan_cuoi[ma] = nil
    return
  end
  local now = millis():tofloat()
  if lan_cuoi[ma] == nil or now - lan_cuoi[ma] >= P_LAP:get() * 1000 then
    lan_cuoi[ma] = now
    gcs:send_text(muc, text)
  end
end

local function update()
  local ga = P_HOVER:get()
  bao("ga", ga and ga > P_GA:get(), 4,
      string.format("Lua: ga treo cao %.2f > %.2f, tai qua nang?", ga or 0, P_GA:get()))

  local v = battery:voltage(0)
  local a = battery:current_amps(0)
  local co_tai = arming:is_armed() and a ~= nil and a >= P_PA:get()
  bao("pin", co_tai and v < P_PV:get(), 4,
      string.format("Lua: pin yeu khi co tai %.2f V (%.0f A) < %.1f V", v, a or 0, P_PV:get()))
  return update, 1000
end

gcs:send_text(6, "Lua canh_bao.lua: san sang")
return update, 2000
