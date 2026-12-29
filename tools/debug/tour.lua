-- QA tour modes on top of warp.lua (load both, warp.lua first). tools/tour.py writes the job file and runs this.
--   --var "JOB=dofile(ROOT .. 'work/qa/tour_en/<block>/job.lua')"
-- JOB fields:
--   route   0..3: the heroine whose event and message banks are loaded
--   events  { {event, option, level, message}, .. }: play these events one after the other through the game's own
--           event engine (backdrop, portrait, choice boxes). option: which choice to take (0..3), level: which slot the
--           measure picks (see docs/re/text.md, Branches), message: optional id shown instead of the event's own line.
--   diary   { {first, second}, .. }: message ids of diary pages, oldest first; every page of the book is shown.
-- Shots: m<route>_<id>_p<page>.png per dialogue page, c_<first option>.png per choice, d_<first>_<second>_<n>.png per
-- diary spread. Every message the game expands is logged as TEXT <bank * 10000h + id>, every EXE string it draws as
-- TEXT <address>, the lines textcover.py reads (build/strings.tsv holds the same numbers).

local mem = PCSX.getMemPtr()
local function peek(a) return mem[a % 0x200000] end
local function poke(a, v) mem[a % 0x200000] = v % 256 end
local function half(a) return peek(a) + 256 * peek(a + 1) end
local function poke16(a, v) poke(a, v); poke(a + 1, math.floor((v % 65536) / 256)) end
local function poke32(a, v) poke16(a, v % 65536); poke16(a + 2, math.floor(v / 65536)) end
local function regs() return PCSX.getRegisters().GPR.n end

local logged = {}
local function text(n)
  if not logged[n] then
    logged[n] = true
    L.log(string.format("TEXT %X", n))
  end
end

local job = JOB or {}
local shot_at, shot_name = 0, nil
local function shoot(delay, name) shot_at, shot_name = L.frame + delay, name end

local function string_at(value)
  local a = tonumber(value) % 0x100000000
  if a >= 0x80010000 and a < 0x800AE124 then text(a) end
end
L.on_exec(0x80030518, function() string_at(regs().a1) end)  -- draw_string(window, string)
L.on_exec(0x8006744C, function()  -- sprintf(buffer, format, ..): drawn from the buffer
  local r = regs()
  local ra = tonumber(r.ra) % 0x100000000
  if ra < 0x80030000 then  -- the game's own calls, not the libraries'
    string_at(r.a1); string_at(r.a2); string_at(r.a3)
    local sp = tonumber(r.sp) + 0x10
    local v = half(sp) + 65536 * half(sp + 2)
    if v >= 0x80010000 and v < 0x800AE124 then text(v) end
  end
end)

-- Events ------------------------------------------------------------------------------------------------------------
local ev, at, seen, message, page, picked = job.events, 0, {}, nil, 0, false

L.on_exec(0x8001D28C, function()  -- expand_mess(bank, id)
  local r = regs()
  local pass = ev and ev[at]
  if pass and pass[4] and tonumber(r.ra) % 0x100000000 == 0x8001EF8C then r.a1 = pass[4] end
  message, page = tonumber(r.a1) % 65536, 0
  local bank = message < 230 and 1 or peek(0x800AE32C) + 1  -- the first 230 slots are the same in every bank
  text(0x10000 * bank + message)
end)

if ev then
  local patched = false
  L.on_exec(0x800151E4, function()  -- the prologue was skipped, warp.lua has set the player up
    if patched then return end
    patched = true
    poke(0x800C2FF5, job.route)
    poke(0x800AE32C, job.route)
    poke32(0x8001C918, 0x10000047)  -- show_dialogue: print at once, still wait for the button
    poke32(0x80015268, 0x0800548F)  -- after an event: back to 8001523C, where the next one loads its pictures
    poke32(0x80015264, 0x34040004)  -- shorter fades between events
    poke32(0x80015250, 0x34040004)
    PCSX.invalidateCache()
  end)
  L.on_exec(0x8001523C, function()
    at = at + 1
    if at > #ev then
      L.log("TOUR_DONE frame " .. L.frame)
      L.stop()
    else
      L.log(string.format("EVENT %d option %d level %d frame %d", ev[at][1], ev[at][2], ev[at][3], L.frame))
    end
  end)
  for _, entry in ipairs({ 0x80020424, 0x800204A0, 0x8001EAB0 }) do  -- backdrop, portrait, event
    L.on_exec(entry, function() if ev[at] then regs().a0 = ev[at][1] end end)
  end
  L.on_exec(0x8001ED34, function() if ev[at] then regs().v0 = ev[at][3] end end)  -- the measure's level
  L.on_exec(0x8001F0E0, function() regs().v0 = 0 end)  -- every option of a choice is open
  L.on_exec(0x8001CBAC, function()  -- wait_confirm
    page = page + 1
    local name = string.format("m%d_%04d_p%d.png", job.route + 1, message, page)
    if seen[name] then
      L.press("-", 3)
    else
      seen[name] = true
      shoot(10, name)
      L.press("-", 13)
    end
    L.press("circle", 5)
  end)
  local first
  L.on_exec(0x8001F0C4, function()
    local a = tonumber(regs().s3)
    first, picked = half(a + 0x16), false
    local options = 0
    for i = 0, 3 do if half(a + 0x16 + 8 * i) < 0x8000 then options = options + 1 end end
    message = options
  end)
  L.on_exec(0x8001F204, function()  -- the choice is on screen
    local name = string.format("c_m%d_%04d.png", job.route + 1, first)
    if seen[name] then
      L.press("-", 6)
    else
      seen[name] = true
      shoot(14, name)
      L.press("-", 18)
    end
    L.press("circle", 5)
  end)
  L.on_exec(0x8001F2E4, function()
    if not picked and ev[at] then
      picked = true
      regs().s0 = ev[at][2]
    end
  end)
end

-- Diary -------------------------------------------------------------------------------------------------------------
local INDEX, LAST, PAGE2 = 0x800AE1C4, 0x800ADB2C, 0x800AE1CC
local open, wait, spreads = false, 0, 0

if job.diary then
  L.on_exec(0x800151E8, function()
    poke(0x800C2FF5, job.route)
    poke(0x800AE32C, job.route)
    for i, pair in ipairs(job.diary) do
      poke16(0x800D00C4 + (i - 1) * 10, pair[1])
      poke16(0x800D00C4 + (i - 1) * 10 + 2, pair[2])
    end
    poke16(LAST, #job.diary - 1)
    poke16(0x800C35FC, #job.diary - 1)
  end)
  L.on_exec(0x800240D0, function()
    if not open then
      open, wait = true, L.frame + 60
      L.log("DIARY open frame " .. L.frame)
    end
  end)
end

L.on_frame(function(n)
  if shot_name and n >= shot_at then
    L.shot(shot_name)
    shot_name = nil
  end
  if open and n == wait then
    local i = half(INDEX)
    local pair = job.diary[i + 1]
    spreads = spreads + 1
    L.shot(string.format("d_m%d_%04d_%04d_%d.png", job.route + 1, pair[1], pair[2], half(PAGE2)))
    if i == 0 and half(PAGE2) == 0 then
      L.log("TOUR_DONE frame " .. n .. " spreads " .. spreads)
      L.stop()
    else
      L.press("left", 6)
      wait = n + 120
    end
  end
end)
