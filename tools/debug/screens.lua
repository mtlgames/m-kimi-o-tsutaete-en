-- Menu screens for the phase 8 QA tour, on top of warp.lua and tour.lua (which logs the strings the game draws).
-- tools/screens.py sets these from tools/debug/screens.tsv:
--   POKES = { {address, byte}, .. }          written when the game state is set up (after warp.lua's own values)
--   GIVEN = 'MMMMMMMM'                       the player's given name (warp.lua takes SURNAME)
--   HOLD  = { {pc, 'a0', value, n}, .. }     a register's value each time the game reaches pc, from the nth time on
--   NAME, STEPS = 'gifts', { 2450, '*', 'down', '*' }
--       a number waits, '*' takes the shot NAME_nn.png, a button is held for 4 frames and 40 more pass. The first
--       number leaves the pad to warp.lua (an emu.py route would silence the buttons warp.lua presses).

local mem = PCSX.getMemPtr()

local function poke(a, v) mem[a % 0x200000] = v end
local function peek(a) return mem[a % 0x200000] end

L.on_exec(0x800151E8, function()
  for _, p in ipairs(POKES or {}) do poke(p[1], p[2]) end
  if GIVEN then
    for i = 1, #GIVEN do poke(0x800C2FDA + i - 1, GIVEN:byte(i)) end
    poke(0x800C2FDA + #GIVEN, 0)
  end
end)

for _, h in ipairs(HOLD or {}) do
  local times = 0
  L.on_exec(h[1], function()
    times = times + 1
    local value = tonumber(PCSX.getRegisters().GPR.n[h[2]])
    if times >= (h[4] or 1) then
      PCSX.getRegisters().GPR.n[h[2]] = h[3]
      L.log(string.format("HOLD %X %s = %d (was %d) frame %d", h[1], h[2], h[3], value, L.frame))
    end
  end)
end

-- Strings the game copies itself, without draw_string or sprintf: the default names, the words of an empty save slot.
local function word(a) return peek(a) + 256 * peek(a + 1) + 65536 * peek(a + 2) + 16777216 * peek(a + 3) end
for pc, address in pairs({ [0x80028C48] = 0x80012DCC, [0x80028C80] = 0x80012DD4 }) do
  L.on_exec(pc, function() L.log(string.format("TEXT %X", address)) end)
end
for pc, pointer in pairs({ [0x800224EC] = 0x800ADB14, [0x80022524] = 0x800ADB18 }) do
  L.on_exec(pc, function() L.log(string.format("TEXT %X", word(pointer))) end)
end

local step, due, count = 1, 0, 0
L.on_frame(function(n)
  while n >= due do
    local s = STEPS[step]
    step = step + 1
    if s == nil then
      L.log("SCREEN_DONE frame " .. n)
      L.stop()
      due = math.huge
    elseif s == "*" then
      L.shot(string.format("%s_%02d.png", NAME, count))
      count = count + 1
    elseif type(s) == "number" then
      due = n + s
    else
      L.press(s, 4)
      due = n + 44
    end
  end
end)
