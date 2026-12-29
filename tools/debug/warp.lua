-- Debug warp & string viewer for m [emu]: Kimi o Tsutaete (PS1, SLPS-00393).
-- Usage:
--   python -X utf8 tools/skill.py emu.py "rom/m [emu] - Kimi o Tsutaete (Japan).cue" \
--     --out work/qa/warp --script tools/debug/warp.lua --var "SCENE='daily_ability'" --debugger --frames 2400 --smoke
-- Options (--var NAME=VAL):
--   SCENE='name'          Warp from cold boot to any scene in SCENES (omit for --sav-cases passive check)
--   SCENE_FLAG / SCENE_VAL RAM byte proving the scene is reached (set by scene_states.py regen)
--   GOD=1                 Keep stamina at 99 and clear sick days every frame
--   FAST=1                Max stats (99), 99,999 yen, instant dialogue text
--   VIEW_START / VIEW_END String viewer: show MESS IDs [VIEW_START..VIEW_END] for VIEW_ROUTE (0..3, default 0)
--                         in the game's own dialogue box, logging "TEXT <route>:<id>" and shooting each page.

local mem = PCSX.getMemPtr()
local function peek(a) return mem[a % 0x200000] end
local function poke(a, v) mem[a % 0x200000] = v % 256 end
local function poke16(a, v)
  local o = a % 0x200000
  v = v % 65536
  mem[o] = v % 256
  mem[o + 1] = math.floor(v / 256) % 256
end
local function poke32(a, v)
  local o = a % 0x200000
  if v < 0 then v = v + 4294967296 end
  mem[o] = v % 256
  mem[o + 1] = math.floor(v / 256) % 256
  mem[o + 2] = math.floor(v / 65536) % 256
  mem[o + 3] = math.floor(v / 16777216) % 256
end
local function write_str(a, s)
  local o = a % 0x200000
  for i = 1, #s do mem[o + i - 1] = s:byte(i) end
  mem[o + #s] = 0
end

-- Helper: initialize default player (Ueno / Kosuke, the English build's defaults), route, day, stats, items, diary.
local function init_game_state(cfg)
  local route = cfg.route or 0
  local day = cfg.day or 5
  write_str(0x800C2FD0, "Ueno")    -- surname
  write_str(0x800C2FDA, "Kosuke")  -- given name
  if SURNAME then
    assert(#SURNAME <= 8)
    write_str(0x800C2FD0, SURNAME)
  end
  poke(0x800C2FE4, 10)                                       -- birthday month
  poke(0x800C2FE5, 15)                                       -- birthday day
  poke(0x800C2FE6, 0)                                        -- blood type A
  poke(0x800C2FF5, route)                                    -- player.route
  poke(0x800AE32C, route)                                    -- active route index
  poke(0x800C35F7, day)                                      -- calendar day index (0=10/1 .. 84=12/24)
  poke(0x800AE303, cfg.clear_flags or 0x07)                  -- clear flags (0x07 = all 3 base routes cleared)
  if cfg.money then poke32(0x800C2FF8, cfg.money) end
  if cfg.stamina then poke(0x800C2FE9, cfg.stamina) end
  if cfg.sick then poke(0x800C2FF7, cfg.sick) end
  if cfg.feeling then poke(0x800C36F8 + route * 4 + 0, cfg.feeling) end
  if cfg.progress then poke(0x800C36F8 + route * 4 + 1, cfg.progress) end
  if cfg.branch then poke16(0x800C35FA, cfg.branch) end
  if cfg.date_flag then poke16(0x800AE3EC, cfg.date_flag) end
  if cfg.items then
    -- Owned gift IDs at 0x80068838 (u8/u16 list) + count at 0x800AD9F4
    for i, item_id in ipairs(cfg.items) do
      poke(0x80068838 + (i - 1), item_id)
    end
    poke32(0x800AD9F4, #cfg.items)
  end
  if cfg.diary_entries then
    -- Diary history at 0x800D00C4 (10 B/entry: s16 msg1, s16 msg2, ...) + last index at 0x800ADB2C
    for i, pair in ipairs(cfg.diary_entries) do
      local base = 0x800D00C4 + (i - 1) * 10
      poke16(base + 0, pair[1])
      poke16(base + 2, pair[2])
    end
    poke16(0x800ADB2C, #cfg.diary_entries - 1)
    poke16(0x800C35FC, #cfg.diary_entries - 1)
  end
end

-- PROJECT 2: scene definitions (mode + parameters)
local SCENES = {
  -- Boot, opening, title
  boot_logo         = { mode = "boot_logo" },
  opening_crest     = { mode = "opening_crest" },
  title_start       = { mode = "title", press_start = false },
  title_menu        = { mode = "title", press_start = true },
  -- Name / birthday / blood-type entry (ENTRY.BDP: 2 tabs — hira, kata+alpha+digits)
  name_entry_hira   = { mode = "entry", stage = 0, tab = 0 },
  name_entry_kata   = { mode = "entry", stage = 0, tab = 1 },
  birthday_entry    = { mode = "entry", stage = 1 },
  bloodtype_entry   = { mode = "entry", stage = 2 },
  -- Prologue heroine quiz (choice box)
  prologue_quiz     = { mode = "prologue_quiz" },
  -- Main daily schedule (COMMON.BDP + ICON01.BDP)
  daily_ability     = { mode = "daily", route = 0, day = 5, tab = 1 },
  daily_personality = { mode = "daily", route = 0, day = 5, tab = 2 },
  -- Daily submenus
  school_map        = { mode = "daily_action", route = 0, day = 6, action = 0 },
  parttime_jobs     = { mode = "daily_action", route = 0, day = 5, action = 3 },
  weekend_job       = { mode = "daily_action", route = 0, day = 5, action = 3, weekend = true },
  shop_items        = { mode = "daily_action", route = 0, day = 5, action = 4, money = 50000 },
  system_menu       = { mode = "daily_action", route = 0, day = 5, action = 6 },
  -- System submenu -> Save / Load / Profile Cards (POLPOL1..4)
  save_menu         = { mode = "system_sub", route = 0, day = 5, sub = 0 },
  load_menu         = { mode = "load_menu" },
  profile_takami    = { mode = "system_sub", route = 0, day = 5, sub = 2 },
  profile_kaoru     = { mode = "system_sub", route = 1, day = 5, sub = 2 },
  profile_miyuki    = { mode = "system_sub", route = 2, day = 5, sub = 2 },
  profile_mayumi    = { mode = "system_sub", route = 3, day = 5, sub = 2 },
  -- Exchange Diary & Reply / Present / Date-Spot Selection (DIARY00, MG01..04, MTP13)
  diary_read        = { mode = "system_sub", route = 0, day = 5, sub = 1,
                        diary_entries = { {905, 910}, {915, 920} } },  -- her answer, then the next entry
  diary_stress      = { mode = "system_sub", route = 0, day = 5, sub = 1,
                        diary_entries = { {896, 903}, {897, 904} } },
  diary_choices     = { mode = "prologue_quiz", four = true },
  diary_reply       = { mode = "diary_night", route = 0, day = 9, sub = "reply",
                        items = {0, 1, 2, 3, 4}, diary_entries = { {1000, 1001} } },
  diary_present     = { mode = "diary_night", route = 0, day = 9, sub = "present",
                        items = {0, 1, 2, 3, 4}, diary_entries = { {1000, 1001} } },
  diary_date_spots  = { mode = "diary_night", route = 0, day = 9, sub = "date",
                        items = {0, 1, 2, 3, 4}, diary_entries = { {1000, 1001} } },
  -- Events: 4 heroine intros, date, sickbed, good/bad endings, credits
  event_route1_intro = { mode = "intro_event", route = 0 },
  event_route2_intro = { mode = "intro_event", route = 1 },
  event_route3_intro = { mode = "intro_event", route = 2 },
  event_route4_intro = { mode = "intro_event", route = 3 },
  event_date         = { mode = "daily", route = 0, day = 10, date_flag = 2, feeling = 80 },
  event_sick         = { mode = "daily", route = 0, day = 5, stamina = 5, sick = 1 },
  ending_good_takami = { mode = "daily", route = 0, day = 84, progress = 85, branch = 0 },
  ending_bad_takami  = { mode = "daily", route = 0, day = 84, progress = 10, branch = 0, adv_pages = 2 },
  ending_good_mayumi = { mode = "daily", route = 3, day = 84, progress = 85, branch = 0 },
  credits            = { mode = "credits", route = 0 },
}

-- PROJECT 4: opt-in cheats, applied every frame
local function cheats()
  if GOD then
    if peek(0x800C35F0) > 0 then
      poke(0x800C2FE9, 99) -- stamina
      poke(0x800C2FF7, 0)  -- sick days
    end
  end
  if FAST then
    if peek(0x800C35F0) > 0 then
      for o = 0x17, 0x22 do poke(0x800C2FD0 + o, 99) end
      poke32(0x800C2FF8, 99999)
    end
  end
end

-- String viewer configuration (when VIEW_START is set)
local viewer_active = VIEW_START ~= nil
local cfg = nil
if viewer_active then
  cfg = { mode = "viewer", route = VIEW_ROUTE or 0 }
elseif SCENE ~= nil and SCENE ~= "" then
  cfg = SCENES[SCENE]
  if not cfg then error("warp.lua: no scene " .. tostring(SCENE)) end
end

local warped = (cfg == nil) -- no SCENE: passive flag check for --sav-cases
local boot_patched = false
local state_init_done = false
local action_stage = 0

-- String viewer state
local v_cur = VIEW_START or 0
local v_end = VIEW_END or v_cur
local v_route = (VIEW_ROUTE or 0) + 1
local v_in_box = false
local v_page = 0
local v_wait_shot = 0
local v_orig_ef9c = 0x878308C0 -- lh $v1, 0x8c0($gp) at 0x8001EF9C

-- Register exec hooks ONLY when warping or running string viewer (not needed for passive --sav-cases without --debugger)
if cfg ~= nil then
  -- Hook main game task right before Title/Opening (0x80014F8C): all system init done!
  L.on_exec(0x80014F8C, function()
    if boot_patched then return end
    boot_patched = true
    local m = cfg.mode
    if m == "boot_logo" then
      warped = true
      L.log("WARP " .. tostring(SCENE) .. " frame " .. L.frame)
      return
    end
    if m == "opening_crest" then
      -- Skip SIG boot logo (0x8001B5D0: jal 0x8001ba0c -> nop)
      poke32(0x8001B5D0, 0x00000000)
      PCSX.invalidateCache()
      return
    end
    if m == "title" then
      -- Skip SIG boot logo (0x8001B5D0 -> nop)
      poke32(0x8001B5D0, 0x00000000)
      PCSX.invalidateCache()
      return
    end
    if m == "load_menu" then
      -- Skip Opening/Title, return v0=1 (Continue -> Load menu at 0x80014FB8)
      poke32(0x80014FA4, 0x34020001) -- ori $v0, $zero, 1
      PCSX.invalidateCache()
      warped = true
      L.log("WARP " .. tostring(SCENE) .. " frame " .. L.frame)
      return
    end

    -- All remaining modes enter via New Game path (0x8001507C): skip Opening/Title returning v0=0
    poke32(0x80014FA4, 0x34020000) -- ori $v0, $zero, 0
    if m == "entry" then
      PCSX.invalidateCache()
      warped = true
      L.log("WARP " .. tostring(SCENE) .. " frame " .. L.frame)
      return
    end

    -- Skip Name Entry (0x8001507C: jal 0x800286c4 -> nop)
    poke32(0x8001507C, 0x00000000)

    if m == "prologue_quiz" then
      PCSX.invalidateCache()
      warped = true
      L.log("WARP " .. tostring(SCENE) .. " frame " .. L.frame)
      return
    end

    -- Skip Prologue Quiz (0x800151E0: jal 0x800279fc -> nop) & pre-intro waits
    poke32(0x800151E0, 0x00000000)
    poke32(0x800151FC, 0x00000000)
    poke32(0x80015210, 0x00000000)

    if m == "credits" then
      -- Jump straight from 0x8001522C to ending/credits sequence (0x80015798, incl. fade-in!),
      -- shorten 900f black wait in 0x8001B81C to 16 frames
      poke32(0x8001522C, 0x080055E6) -- j 0x80015798
      poke32(0x8001B870, 0x34040010) -- ori $a0, $zero, 0x10 (instead of 0x384)
      PCSX.invalidateCache()
      warped = true
      L.log("WARP " .. tostring(SCENE) .. " frame " .. L.frame)
      return
    end

    if m == "viewer" then
      -- Force instant-print path in show_dialogue (0x8001C918: bne -> b 0x8001ca38) while keeping wait_confirm (a2=0)!
      poke32(0x8001C918, 0x10000047)
    end
    if m ~= "intro_event" and m ~= "viewer" then
      -- Skip intro event 0x0A BG/GIRL load, fade, event, and post-intro waits
      poke32(0x8001523C, 0x00000000)
      poke32(0x80015244, 0x00000000)
      poke32(0x8001524C, 0x00000000)
      poke32(0x80015258, 0x00000000)
      poke32(0x80015260, 0x00000000)
      poke32(0x80015284, 0x00000000)
      poke32(0x80015298, 0x00000000)
    end

    if m == "diary_night" then
      -- Skip Daily Schedule (0x800155C0: jal 0x8001595c -> nop) so it flows straight to nighttime Diary 0x80024000!
      poke32(0x800155C0, 0x00000000)
      -- Inside diary reply (0x80025D8C): replace jal 0x8001eab0 with jal 0x80036d94 (1-frame VSync wait)
      -- so reply buttons appear immediately without the opening circle edge triggering option 0!
      poke32(0x80025D8C, 0x0C00DB65) -- jal 0x80036d94
    end

    PCSX.invalidateCache()
    warped = true
    L.log("WARP " .. tostring(SCENE or "viewer") .. " frame " .. L.frame)
  end)

  -- Opening crest: jump opening loop straight to step 2 (0x8001A300 = school crest card)
  if cfg.mode == "opening_crest" then
    local jumped = false
    L.on_exec(0x8001B6A8, function()
      if not jumped then
        jumped = true
        PCSX.getRegisters().GPR.n.s1 = 2
        warped = true
        L.log("WARP opening_crest step=2 frame " .. L.frame)
      end
    end)
  end

  -- Title screen: skip opening loop ($s2 = 0 at 0x8001B6A0 -> jumps to 0x8001AE40)
  if cfg.mode == "title" then
    local skipped_op = false
    L.on_exec(0x8001B6A0, function()
      if not skipped_op then
        skipped_op = true
        PCSX.getRegisters().GPR.n.s2 = 0
        warped = true
        L.log("WARP " .. tostring(SCENE) .. " frame " .. L.frame)
      end
    end)
    if cfg.press_start then
      local pressed = false
      L.on_exec(0x8001B0EC, function()
        if not pressed then
          pressed = true
          L.press("-", 20)
          L.press("start", 6)
        end
      end)
    end
  end

  -- Name / Birthday / Blood-type entry automation
  if cfg.mode == "entry" then
    local stage_set = false
    if cfg.stage > 0 then
      L.on_exec(0x80028798, function()
        if not stage_set then
          stage_set = true
          PCSX.getRegisters().GPR.n.s1 = cfg.stage
          L.log("ENTRY stage=" .. cfg.stage .. " frame " .. L.frame)
        end
      end)
    elseif (cfg.tab or 0) > 0 then
      local sent_tab = false
      L.on_exec(0x80028790, function()
        if sent_tab then return end
        sent_tab = true
        L.press("-", 30)
        for _ = 1, cfg.tab do
          L.press("r1", 6)
          L.press("-", 30)
        end
      end)
    end
  end

  -- Initialize game state right where Prologue Quiz was skipped (0x800151E4)
  L.on_exec(0x800151E4, function()
    if state_init_done then return end
    state_init_done = true
    init_game_state(cfg)
    L.log(string.format("INIT route=%d day=%d frame=%d", cfg.route or 0, cfg.day or 5, L.frame))
  end)

  -- Daily Schedule tab switch or forced action dispatch
  if cfg.weekend then
    local moved = false
    L.on_exec(0x800181C0, function()
      if moved then return end
      moved = true
      L.press("-", 20)
      L.press("up", 6)
    end)
  end
  if cfg.mode == "daily" and cfg.tab == 2 then
    local switched = false
    L.on_exec(0x80016D9C, function()
      if not switched then
        switched = true
        L.press("-", 25)
        L.press("r1", 6)
      end
    end)
  end

  if cfg.mode == "daily_action" or cfg.mode == "system_sub" then
    L.on_exec(0x80016D9C, function()
      if action_stage == 0 then
        action_stage = 1
        L.press("-", 15)
        L.press("circle", 6)
      end
    end)
    L.on_exec(0x80016330, function()
      if action_stage == 1 then
        action_stage = 2
        local act = (cfg.mode == "system_sub") and 6 or cfg.action
        PCSX.getRegisters().GPR.n.a0 = act
        L.log("ACTION " .. act .. " frame " .. L.frame)
      end
    end)
  end

  if cfg.mode == "system_sub" then
    L.on_exec(0x800214E0, function()
      if action_stage == 2 then
        action_stage = 3
        L.press("-", 20)
        L.press("circle", 6)
      end
    end)
    L.on_exec(0x80021610, function()
      if action_stage == 3 then
        action_stage = 4
        PCSX.getRegisters().GPR.n.a0 = cfg.sub
        L.log("SYSTEM_SUB " .. cfg.sub .. " frame " .. L.frame)
      end
    end)
  end

  -- Nighttime Diary -> Reply menu / Present / Date-spot selection
  if cfg.mode == "diary_night" then
    local dstage = 0
    L.on_exec(0x800240E0, function()
      if dstage == 0 then
        dstage = 1
        L.press("-", 40)
        L.press("circle", 6)
      end
    end)
    L.on_exec(0x80025DD8, function()
      if dstage == 1 then
        dstage = 2
        L.log("DIARY_REPLY ready frame " .. L.frame)
        if cfg.sub == "present" then
          L.press("-", 20)
          L.press("down", 6)
          L.press("-", 20)
          L.press("circle", 6)
        elseif cfg.sub == "date" then
          L.press("-", 20)
          L.press("down", 6)
          L.press("-", 20)
          L.press("down", 6)
          L.press("-", 20)
          L.press("circle", 6)
        end
      end
    end)
  end

  -- Prologue quiz: advance opening narration straight onto the choice box (stop when 0x8001F108 fires)
  if cfg.mode == "prologue_quiz" then
    local in_choice = false
    if cfg.four then
      -- Exercise the four-way layout with the first diary replies.
      L.on_exec(0x8001F0C4, function()
        local p = PCSX.getRegisters().GPR.n.s3
        for i = 0, 3 do poke16(p + 0x16 + 8*i, 899+i) end
      end)
    end
    L.on_exec(0x8001F108, function()
      if not in_choice then
        in_choice = true
        L.log("PROLOGUE_CHOICE frame " .. L.frame)
      end
    end)
    L.on_exec(0x8001CBAC, function()
      if not in_choice then
        L.press("-", 8)
        L.press("circle", 6)
      end
    end)
  end

  -- Optional page advance for events that share an opening page (e.g., ending_bad_takami)
  if cfg.adv_pages then
    local adv_left = cfg.adv_pages
    L.on_exec(0x8001CBAC, function()
      if adv_left > 0 then
        adv_left = adv_left - 1
        L.press("-", 8)
        L.press("circle", 6)
      end
    end)
  end

  -- String Viewer hooks: intercept expand_mess (0x8001D28C), shoot every page at wait_confirm (0x8001CBAC),
  -- and loop 0x8001EF9C -> 0x8001EF7C across [VIEW_START..VIEW_END]!
  if cfg.mode == "viewer" then
    L.on_exec(0x8001D28C, function()
      if v_cur <= v_end then
        local r = PCSX.getRegisters()
        r.GPR.n.a1 = v_cur
        v_in_box = true
        v_page = 0
        L.log(string.format("TEXT m%d_%04d", v_route, v_cur))
        -- Loop 0x8001EF9C back to 0x8001EF7C while more IDs remain
        if v_cur < v_end then
          poke32(0x8001EF9C, 0x08007BDF) -- j 0x8001EF7C
          PCSX.invalidateCache()
        else
          poke32(0x8001EF9C, v_orig_ef9c)
          PCSX.invalidateCache()
        end
      end
    end)
    -- Let the first page finish drawing before capturing and advancing.
    L.on_exec(0x8001CBAC, function()
      if v_in_box then
        v_page = v_page + 1
        v_wait_shot = L.frame + 10
        L.press("-", 12)
        L.press("circle", 6)
      end
    end)
    -- Right after show_dialogue returns (0x8001EF9C): advance to next ID or stop!
    L.on_exec(0x8001EF9C, function()
      if v_in_box then
        v_cur = v_cur + 1
        if v_cur > v_end then
          v_in_box = false
          L.log("VIEWER_DONE frame " .. L.frame)
          L.stop()
        end
      end
    end)
  end
end

if TRACE_BOX then
  local seen = {}
  local function half(a) return peek(a) + 256*peek(a+1) end
  L.on_exec(0x80030518, function()
    local r = PCSX.getRegisters().GPR.n
    local p = r.a0
    local key = string.format("%08X %08X", tonumber(r.ra), tonumber(p))
    if seen[key] then return end
    seen[key] = true
    L.log(string.format("BOX %s xy=%d,%d rect=%d,%d..%d,%d cap=%d", key,
      half(p+0x18), half(p+0x1A), half(p+0x20), half(p+0x24),
      half(p+0x22), half(p+0x26), half(p+0x44)))
  end)
end

local last
L.on_frame(function(n)
  cheats()
  if viewer_active and v_wait_shot > 0 and n == v_wait_shot then
    v_wait_shot = 0
    L.shot(string.format("m%d_%04d_p%d.png", v_route, v_cur, v_page))
  end
  if SCENE_FLAG then
    local ok = warped and peek(SCENE_FLAG) == SCENE_VAL
    if ok ~= last then
      L.log((ok and "SCENE_OK " or "SCENE_FAIL ") .. (SCENE or "-") .. " frame " .. n)
      last = ok
    end
  end
end)
