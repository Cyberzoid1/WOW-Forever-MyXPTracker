-- Scenario run by run_sim.py. M = wowmock, XPTrackerLoggerDB may be preloaded from a fixture.
FAILS = 0
local function check(cond, msg)
    if not cond then FAILS = FAILS + 1 end
    print((cond and "PASS " or "FAIL ") .. msg)
end

local function graphState()
    local p, out = M.panel, {}
    out.top = p.yLabels[3].label._text
    out.clipped, out.maxRate = 0, 0
    for i = 1, #p.data do
        local d = p.data[i]
        if d.clipped then out.clipped = out.clipped + 1 end
        if d.rate and d.rate > out.maxRate then out.maxRate = d.rate end
    end
    return out
end

local function resetView()
    XPTrackerLoggerDB.gameTime, XPTrackerLoggerDB.spansOn, XPTrackerLoggerDB.clip = false, {}, true
end

function RUN(addon, fromFixture)
    M.load(addon)
    if XPTrackerLoggerDB then resetView() end
    if fromFixture then
        local key, c = next(XPTrackerLoggerDB.chars)
        M.name, M.realm = key:match("^([^-]+)%-(.+)$")
        local last = c.log[#c.log]
        M.T, M.lvl, M.xp, M.xpmax = (c.lastSeen or last.t) + 60, last.lvl, last.cur, last.max
        print(string.format("fixture: %s, %d entries, level %d", key, #c.log, M.lvl))
    else
        M.xp, M.xpmax, M.lvl = 100, 31700, 24
    end
    M.login()
    check(M.panel ~= nil, "hover panel built")

    -- 30 minutes of kills with a big quest turn-in in the middle
    for i = 1, 60 do
        M.tick(30); M.gain(200, "kill")
        if i == 30 then M.gt = M.gt + 0.2; M.gain(5000, "quest") end
    end
    M.tick(2)
    SlashCmdList.XPTRACKERLOGGER("panel")
    XPTrackerLoggerDB.spanIdx = 2                 -- 30m view
    M.tick(1)
    local g = graphState()
    print(string.format("  30m view: axis top %s, tallest bar %.0f xp/hr, clipped bars %d", g.top, g.maxRate, g.clipped))
    check(g.clipped >= 1, "quest spike is clipped instead of setting the scale")

    SlashCmdList.XPTRACKERLOGGER("clip"); M.tick(1)
    local g2 = graphState()
    print(string.format("  clip off: axis top %s, clipped bars %d", g2.top, g2.clipped))
    check(g2.clipped == 0, "clip off shows full scale")
    SlashCmdList.XPTRACKERLOGGER("clip")

    local c = XPTrackerLoggerDB.chars[M.guid]
    check(c ~= nil, "character record is keyed by GUID")
    local n = { kill = 0, quest = 0, other = 0, none = 0 }
    local L = XPTrackerLogger.GetLog()
    for _, e in ipairs(L) do n[e.src or "none"] = n[e.src or "none"] + 1 end
    print(string.format("  log: %d entries (kill %d, quest %d, other %d, untagged %d)", #L, n.kill, n.quest, n.other, n.none))
    check(n.quest >= 1, "quest turn-in tagged as quest")

    for s = 1, 5 do XPTrackerLoggerDB.spanIdx = s; M.tick(1) end
    XPTrackerLoggerDB.gameTime = true
    for s = 1, 5 do XPTrackerLoggerDB.spanIdx = s; M.tick(1) end
    XPTrackerLoggerDB.gameTime = false

    -- level-history: /played calibration at login, a death, then play to the next level
    local ls = c.levelStart
    check(ls.exact == true, "/played anchored this level's start (exact played time)")
    check(M.playedShown == 0, "/played request was not printed in chat")
    local playedBefore = (c.online - ls.o)
    print(string.format("  level %d so far: %.0fs played (server said %d at login)", ls.lvl, playedBefore, M.playedLevel))
    local deathsBefore = ls.deaths or 0
    M.fire("PLAYER_DEAD")
    local startLevel = M.lvl
    while M.lvl == startLevel do M.tick(30); M.gain(250, "kill") end
    local rec = c.levels[#c.levels]
    check(rec and rec.lvl == startLevel, "level-up recorded")
    print(string.format("  record: lvl %d, played %ds (exact %s), real %ds, sessions %d, deaths %d, kills %d, quests %d, xp k/q/o %d/%d/%d, zone %s, total %s",
        rec.lvl, rec.played, tostring(rec.playedExact), rec.real, rec.sessions, rec.deaths, rec.kills, rec.quests,
        rec.xpKill, rec.xpQuest, rec.xpOther, rec.zone, tostring(rec.totalPlayed)))
    check(rec.played >= M.playedLevel, "played time includes time before the addon was tracking")
    check(rec.deaths == deathsBefore + 1 and rec.kills > 0, "deaths and kills counted for the level")
    check(c.levelStart.lvl == startLevel + 1 and c.levelStart.exact, "next level starts exact")
    -- level timer on the bar -> level history panel; rest of the bar -> stats panel
    local tz, H = M.frames.XPTrackerLoggerTimer, M.frames.XPTrackerLoggerHistory
    M.bar._OnEnter(M.bar); M.tick(1)
    check(M.panel._shown and not H._shown, "hovering the bar shows stats")
    tz._OnEnter(tz); M.tick(1)
    check(H._shown and not M.panel._shown, "hovering the level timer swaps to level history")
    print("  level history panel:")
    local rows = {}
    for k = 1, #H.cols do
        local i = 0
        for raw in H.cols[k]._text:gmatch("[^\n]+") do
            i = i + 1
            local line = raw:gsub("|c%x%x%x%x%x%x%x%x", ""):gsub("|r", "")
            rows[i] = (rows[i] or "") .. string.format(k == 1 and "%-10s" or "%9s", line)
        end
    end
    for _, r in ipairs(rows) do print("   " .. r) end
    print("   " .. H.foot._text:gsub("|c%x%x%x%x%x%x%x%x", ""):gsub("|r", ""):gsub("\n", "\n   "))
    local lvlCol = H.cols[1]._text
    check(lvlCol:find((startLevel + 1) .. " now", 1, true) and lvlCol:find(tostring(startLevel), 1, true),
        "history shows the current and the completed level")
    M.bar._OnEnter(M.bar); M.tick(1)
    check(M.panel._shown and not H._shown, "back on the bar swaps to stats")
    XPTrackerLoggerDB.showTimer = false; M.tick(1)
    check(not tz._shown, "level timer can be turned off")
    XPTrackerLoggerDB.showTimer = true; M.tick(1)

    -- settings window
    SlashCmdList.XPTRACKERLOGGER("config")
    local S = M.frames.XPTrackerLoggerSettings
    check(S and S._shown, "settings window opens with /mxp config")
    local function click(cb) cb:SetChecked(not cb:GetChecked()); cb._OnClick(cb) end
    S.pace._OnValueChanged(S.pace, 8)
    check(XPTrackerLoggerDB.paceHours == 4, "target slider 8h -> score 100 = 4h  [" .. S.pace.label._text .. " | " .. S.paceNote._text .. "]")
    click(S.effChecks[2])
    check(XPTrackerLoggerDB.effWindow == 1800 and S.effChecks[2]._checked and not S.effChecks[3]._checked, "efficiency window radio -> 30m")
    XPTrackerLoggerDB.spanIdx = 1
    click(S.spanChecks[2]); click(S.spanChecks[3])            -- turn off 30m and 1h
    M.panel.plus._OnClick(M.panel.plus)
    check(XPTrackerLoggerDB.spanIdx == 4, "+ skips disabled zoom levels (15m -> 4h)")
    click(S.spanChecks[4])                                     -- turn off the current one
    check(XPTrackerLoggerDB.spanIdx ~= 4 and XPTrackerLoggerDB.spansOn[XPTrackerLoggerDB.spanIdx] ~= false, "disabling current zoom moves to an enabled one")
    for i = 1, 6 do if S.spanChecks[i]._checked then click(S.spanChecks[i]) end end
    local on = 0
    for i = 1, 6 do if S.spanChecks[i]._checked then on = on + 1 end end
    check(on == 1, "can't disable every zoom level")
    for i = 1, 6 do if not S.spanChecks[i]._checked then click(S.spanChecks[i]) end end
    S.smooth._OnValueChanged(S.smooth, 7)
    check(XPTrackerLoggerDB.smooth == 7, "trend slider sets smoothing")
    click(S.showEff)
    check(XPTrackerLoggerDB.showEff == false, "efficiency bar can be hidden")
    click(S.showEff)
    S.goal:SetText(tostring(M.lvl + 2)); S.goal._OnEnterPressed(S.goal)
    check(c.goal == M.lvl + 2, "goal set from settings")
    S.goal:SetText(""); S.goal._OnEnterPressed(S.goal)
    check(c.goal == nil, "blank goal clears it")
    SlashCmdList.XPTRACKERLOGGER("goal " .. (M.lvl + 1))
    local lv = M.lvl
    while M.lvl == lv do M.tick(30); M.gain(400, "kill") end
    check(c.goal == nil, "goal clears itself when reached")
    SlashCmdList.XPTRACKERLOGGER("config")
    check(not S._shown, "/mxp config toggles it closed")

    SlashCmdList.XPTRACKERLOGGER("scale 110")
    check(XPTrackerLoggerDB.barScale == 1.1, "/mxp scale sets the bar size")
    SlashCmdList.XPTRACKERLOGGER("scale 90")
    check(XPTrackerLoggerDB.pos.y == -4 and XPTrackerLoggerDB.posV2, "bar sits 4px from the top by default")
    for _, cmd in ipairs({ "goal 40", "history", "export", "export log", "pace 3", "smooth 8" }) do SlashCmdList.XPTRACKERLOGGER(cmd) end
    check(true, "all spans, both time modes and slash commands ran without errors")
end

-- Rewind to 10 minutes after the largest XP gain in the fixture and check the graph clips it.
function RUN_LARGEST_GAIN(addon)
    M.load(addon)
    resetView()
    local key, c = next(XPTrackerLoggerDB.chars)
    local big
    for _, e in ipairs(c.log) do if not big or e.xp > big.xp then big = e end end
    M.T = big.t + 600
    while c.log[#c.log].t > M.T do table.remove(c.log) end
    c.lastSeen = nil
    M.name, M.realm = key:match("^([^-]+)%-(.+)$")
    M.lvl, M.xp, M.xpmax = big.lvl, big.cur, big.max
    M.login()
    SlashCmdList.XPTRACKERLOGGER("panel")
    print(string.format("replaying %d xp gain at %s", big.xp, os.date("%Y-%m-%d %H:%M", big.t)))
    for s = 2, 5 do
        XPTrackerLoggerDB.spanIdx = s; M.tick(1)
        local p, clipped = M.panel, 0
        for i = 1, #p.data do if p.data[i].clipped then clipped = clipped + 1 end end
        print(string.format("  %s view: axis top %s, clipped bars %d", p.spanText._text, p.yLabels[3].label._text, clipped))
        check(clipped >= 1, p.spanText._text .. " view clips the spike")
    end
end

-- Session must survive /reload, and be inferred from the log the first time.
function RUN_SESSION(addon)
    local key, c = next(XPTrackerLoggerDB.chars)
    M.name, M.realm = key:match("^([^-]+)%-(.+)$")
    local last = c.log[#c.log]
    M.T, M.lvl, M.xp, M.xpmax = c.lastSeen + 5, last.lvl, last.cur, last.max      -- a /reload right after the save
    c.sessionStart = nil                                                       -- as saved by the previous version
    resetView()
    M.load(addon); M.login(); SlashCmdList.XPTRACKERLOGGER("panel"); M.tick(1)
    local first
    local L = XPTrackerLogger.GetLog()
    for i = #L, 1, -1 do
        if i > 1 and L[i].t - L[i - 1].t > 1800 then first = L[i]; break end
    end
    first = first or L[1]
    print("  inferred session start " .. os.date("!%m-%d %H:%M UTC", c.sessionStart) .. ", expected " .. os.date("!%m-%d %H:%M UTC", first.t))
    check(c.sessionStart == first.t, "session start inferred from the log")
    print("  " .. M.panel.labels._text:match("Session[^\n]*") .. "  =  " .. M.panel.values._text:match("[^\n]*kills, [^\n]*"))
    for i = 1, 10 do M.tick(30); M.gain(500, "kill") end
    local before = M.panel.values._text:match("[^\n]*kills, [^\n]*")
    -- /reload: new addon instance, same saved table, seconds later
    M.tick(3)
    M.reload(addon); SlashCmdList.XPTRACKERLOGGER("panel"); M.tick(1)
    local after = M.panel.values._text:match("[^\n]*kills, [^\n]*")
    print("  before reload: " .. before .. "\n  after reload:  " .. after)
    check(before == after, "session totals survive /reload")
    -- log out for 2 hours (no OnUpdate while logged out): new session
    M.fire("PLAYER_LOGOUT")
    M.T = M.T + 7200; M.gt = M.gt + 7200
    M.reload(addon); SlashCmdList.XPTRACKERLOGGER("panel"); M.tick(1)
    c = XPTrackerLoggerDB.chars[M.guid]                    -- reload re-created the saved table
    check(c.sessionStart >= M.T - 2, "a long logout starts a new session")
end

-- Save format: logout -> WoW-style SavedVariables text -> reload, plus 7-day rollups.
function RUN_STORAGE(addon, fixtureBytes)
    local key, c = next(XPTrackerLoggerDB.chars)
    M.name, M.realm = key:match("^([^-]+)%-(.+)$")
    local last = c.log[#c.log]
    M.T, M.lvl, M.xp, M.xpmax = c.lastSeen + 5, last.lvl, last.cur, last.max
    M.load(addon); M.login(); M.tick(1)
    local before = {}
    for i, e in ipairs(XPTrackerLogger.GetLog()) do before[i] = e end
    local xpBefore = 0
    for _, e in ipairs(before) do xpBefore = xpBefore + e.xp end

    local text = M.reload(addon)
    print(string.format("  saved file: %.1f KB (was %.1f KB in the old format, %.1fx smaller)",
        #text / 1024, fixtureBytes / 1024, fixtureBytes / #text))
    check(#text < fixtureBytes / 2.5, "compact save format is much smaller")
    local after = XPTrackerLogger.GetLog()
    local same = #after == #before
    for i = 1, math.min(#after, #before) do
        local a, b = after[i], before[i]
        if a.t ~= b.t or a.xp ~= b.xp or a.cur ~= b.cur or a.max ~= b.max or a.lvl ~= b.lvl or a.o ~= math.floor(b.o)
            or (a.src or "") ~= (b.src or "") or a.zone ~= b.zone
            or math.abs((a.f or a.xp / a.max) - (b.f or b.xp / b.max)) > 1e-5 then
            same = false; print("  mismatch at " .. i); break
        end
    end
    check(same, string.format("all %d entries survive save -> reload unchanged", #before))
    check(#XPTrackerLogger.GetRollups() == 0, "nothing rolled up while everything is under 7 days old")

    -- 8 days later: everything older than 7 days becomes 10-minute rollups
    M.T = M.T + 8 * 86400; M.gt = M.gt + 8 * 86400
    M.reload(addon)
    local R = XPTrackerLogger.GetRollups()
    local rx, rn, rk, rq = 0, 0, 0, 0
    for _, r in ipairs(R) do rx, rn, rk, rq = rx + r.xp, rn + r.n, rk + r.kills, rq + r.quests end
    print(string.format("  after 8 days: %d raw entries, %d rollups holding %d gains / %d xp (%d kills, %d quests)",
        #XPTrackerLogger.GetLog(), #R, rn, rx, rk, rq))
    check(#XPTrackerLogger.GetLog() == 0 and rn == #before and rx == xpBefore, "old gains rolled up with nothing lost")
    local text2 = M.reload(addon)
    check(#XPTrackerLogger.GetRollups() == #R, "rollups survive save -> reload")
    print(string.format("  saved file with rollups only: %.1f KB", #text2 / 1024))
end

-- The realm name changed / came back blank, splitting one character into two records.
-- Logging in must merge them into one GUID-keyed record, once.
function RUN_SPLIT(addon)
    local keys, big, small = {}, nil, nil
    for k, c in pairs(XPTrackerLoggerDB.chars) do
        keys[#keys + 1] = k
        if k:sub(-1) == "-" then small = c else big = c end
    end
    local bigLog, smallLog = 0, 0
    for _, ch in ipairs(big.logs) do for _ in ch:gmatch("[^\n]+") do bigLog = bigLog + 1 end end
    for _, ch in ipairs(small.logs) do for _ in ch:gmatch("[^\n]+") do smallLog = smallLog + 1 end end
    local bigOnline = big.online
    print(string.format("  fixture: %d records, %d + %d gains, levels in big record: %d", #keys, bigLog, smallLog, #big.levels))
    M.name, M.realm = "Testlock", ""              -- the blank realm name seen in game
    M.T = small.lastSeen + 60; M.lvl, M.xp, M.xpmax = 38, 30000, 80800
    M.load(addon); M.login(); M.tick(1)
    local n = 0
    for _ in pairs(XPTrackerLoggerDB.chars) do n = n + 1 end
    local c = XPTrackerLoggerDB.chars[M.guid]
    local L = XPTrackerLogger.GetLog()
    check(n == 1 and c ~= nil, "split records merged into one GUID-keyed record")
    check(#L == bigLog + smallLog, string.format("all %d gains kept", bigLog + smallLog))
    local sorted, shifted = true, true
    for i = 2, #L do if L[i].t < L[i - 1].t then sorted = false end end
    for i = #L - smallLog + 1, #L do if L[i].o < bigOnline then shifted = false end end
    check(sorted, "merged log is in time order")
    check(shifted, "tonight's gametime continues after last night's")
    check(#c.levels == #big.levels and c.levelStart.lvl == 38 and c.levelStart.t < small.levelStart.t,
        "level history kept and level 38 keeps its original start")
    check(#(c.aliases or {}) == 2, "old keys remembered as aliases: " .. table.concat(c.aliases or {}, " | "))
    SlashCmdList.XPTRACKERLOGGER("panel"); M.tick(1)
    local s4 = M.panel.avgValues._text:match("4h average") and "" or M.panel.avgValues._text
    local tz = M.frames.XPTrackerLoggerTimer; tz._OnEnter(tz); M.tick(1)
    local hist = M.frames.XPTrackerLoggerHistory.cols[1]._text:gsub("|c%x%x%x%x%x%x%x%x", ""):gsub("|r", "")
    check(hist:find("37", 1, true) and hist:find("36", 1, true), "level history panel shows 37 and 36 again")
    -- save + reload, then a realm rename: still one record, no double merge
    M.reload(addon)
    M.realm = "New Realm"
    M.reload(addon)
    n = 0
    for _ in pairs(XPTrackerLoggerDB.chars) do n = n + 1 end
    check(n == 1 and #XPTrackerLogger.GetLog() == bigLog + smallLog, "stable across /reload and a realm rename")
    check(XPTrackerLoggerDB.chars[M.guid].realm == "New Realm", "display realm follows the new name")
end

-- Level history: 10 rows visible, mouse wheel scrolls through every recorded level.
function RUN_HISTORY_SCROLL(addon)
    M.load(addon)
    M.xp, M.xpmax, M.lvl = 1000, 80800, 36
    M.login(); M.tick(4)
    local c = XPTrackerLoggerDB.chars[M.guid]
    for lvl = 12, 35 do                                   -- 24 completed levels (tracking began at 12)
        c.levels[#c.levels + 1] = { lvl = lvl, start = M.T - (40 - lvl) * 7200, ding = M.T - (39 - lvl) * 7200,
            played = 3000 + lvl * 60, real = 7200, playedExact = true, sessions = 1, deaths = lvl % 3,
            kills = 100 + lvl, quests = 5, xpKill = 1, xpQuest = 1, xpOther = 0, zone = "Somewhere" }
    end
    local H, tz = M.frames.XPTrackerLoggerHistory, M.frames.XPTrackerLoggerTimer
    tz._OnEnter(tz); M.tick(1)
    local function rows()
        local t = {}
        for line in H.cols[1]._text:gmatch("[^\n]+") do t[#t + 1] = (line:gsub("|c%x%x%x%x%x%x%x%x", ""):gsub("|r", "")) end
        table.remove(t, 1)                                 -- header
        return t
    end
    local r = rows()
    print("  history default: " .. H.sub._text .. " | first " .. r[1] .. ", last " .. r[#r])
    check(XPTrackerLoggerDB.recentLevels == 10 and #r == 10, "10 rows visible by default")
    check(r[1] == "36 now" and r[10] == "27", "starts with the level in progress, newest first")
    check(H.thumb._shown and H.track._shown, "scrollbar shown when there are more rows than fit")
    for _ = 1, 3 do H._OnMouseWheel(H, -1) end
    r = rows()
    check(r[1] == "33" and H.sub._text:find("4-13 of 25", 1, true), "wheel down scrolls (" .. H.sub._text .. ")")
    for _ = 1, 40 do H._OnMouseWheel(H, -1) end
    r = rows()
    check(r[#r] == "12" and H.sub._text:find("16-25 of 25", 1, true), "stops at the oldest level (" .. H.sub._text .. ")")
    tz._OnMouseWheel(tz, 50); M.tick(1)
    r = rows()
    check(r[1] == "36 now", "wheel over the bar's level timer scrolls too, back to the top")
    check(H.foot._text:find("Tracked from level 12; levels 1-11", 1, true), "footer says where tracking began")
    M.bar._OnEnter(M.bar); M.tick(1)
    check(not H._shown and H.scroll == 0, "scroll position resets when the panel closes")
end

-- Graph y-axis: dashed pace lines (score 25/50/75) labelled in hours per level, sticky scale.
function RUN_SCALE(addon)
    M.load(addon)
    M.xp, M.xpmax, M.lvl = 1000, 80800, 38
    M.login(); M.tick(4)
    XPTrackerLoggerDB.gameTime, XPTrackerLoggerDB.spansOn, XPTrackerLoggerDB.paceHours = false, {}, 3
    for i = 1, 60 do M.tick(30); M.gain(220, "kill") end   -- ~26k xp/hr of kills
    SlashCmdList.XPTRACKERLOGGER("panel")
    XPTrackerLoggerDB.spanIdx = 2; M.tick(1)
    local P = M.panel
    local labels, shown = {}, {}
    for k, ref in ipairs(P.refs) do
        labels[k] = ref.label._shown and ref.label._text or "-"
        local n = 0
        for _, t in ipairs(ref.dashes) do if t._shown then n = n + 1 end end
        shown[k] = n
    end
    print(string.format("  scale top %s | lines 25/50/75 -> %s / %s / %s (dashes %d/%d/%d) | target %.0f xp/hr",
        P.yLabels[3].label._text, labels[1], labels[2], labels[3], shown[1], shown[2], shown[3], 80800 * 0.5 / 3))
    check(labels[2] == "6h" and shown[2] > 20, "target line (score 50) drawn and labelled 6h per level")
    check(labels[1] == "12h" and labels[3] == "4h", "quarter lines labelled 12h (score 25) and 4h (score 75)")
    check(P.scaleTop >= 80800 * 0.5 / 3, "scale always includes the target line")
    check(P.rightTitle._shown, "right axis titled 'per lvl'")

    -- sticky: a scale far too big shrinks only after 30s; one too small grows at once
    local desired = P.scaleTop
    P.scaleTop = desired * 8
    M.tick(10)
    check(P.scaleTop == desired * 8, "scale doesn't shrink straight away")
    for _ = 1, 20 do M.tick(1) end
    check(P.scaleTop == desired * 8, "still waiting 20s after the data dropped")
    for _ = 1, 10 do M.tick(1) end
    check(P.scaleTop == desired, "scale shrinks once the data has stayed under half for 30s")
    P.scaleTop = 1
    M.tick(1)
    check(P.scaleTop == desired, "scale grows immediately when data exceeds it")

    -- bar tooltip shows hours per level
    local i = 30
    P.hits[i]._OnEnter(P.hits[i]); M.tick(1)
    check(P.data[i].lvlRate > 0, "bar has a level pace")
end

-- Rename from MyXPTracker: with the old addon still installed (its MyXPTrackerDB loaded), the first login
-- copies the data over, hides the old bar, disables the old addon and says so. Only once.
function RUN_MIGRATE(addon)
    local legacy = MyXPTrackerDB
    local key, oldc = next(legacy.chars)
    local oldCount, oldLevels = #oldc.log, #(oldc.levels or {})
    local oldBar = CreateFrame("Frame", "MyXPTrackerFrame"); oldBar:Show()
    _G.MyXPTrackerFrame = oldBar
    oldBar:SetScript("OnUpdate", function() end)
    local disabled = {}
    C_AddOns = { DisableAddOn = function(name) disabled[#disabled + 1] = name end }
    M.name, M.realm = key:match("^([^-]+)%-(.+)$")
    local last = oldc.log[#oldc.log]
    M.T, M.lvl, M.xp, M.xpmax = (oldc.lastSeen or last.t) + 5, last.lvl, last.cur, last.max
    check(XPTrackerLoggerDB == nil, "new addon starts with no saved data of its own")
    M.load(addon); M.login(); M.tick(4)
    local newc = XPTrackerLoggerDB and XPTrackerLoggerDB.chars[M.guid]
    check(newc ~= nil and XPTrackerLoggerDB ~= MyXPTrackerDB, "old data copied into XPTrackerLoggerDB")
    check(#XPTrackerLogger.GetLog() == oldCount and #newc.levels == oldLevels,
        string.format("all %d XP gains and %d levels came across", oldCount, oldLevels))
    check(#MyXPTrackerDB.chars[key].log == oldCount, "old addon's own data left untouched")
    check(disabled[1] == "MyXPTracker" and not oldBar._shown and oldBar._OnUpdate == nil, "old addon disabled and its bar hidden")
    local said = false
    for _, line in ipairs(M.printed) do if line:find("copied your data from MyXPTracker", 1, true) then said = true end end
    check(said, "chat says what happened")
    -- next login: new data already exists, nothing is copied again
    disabled = {}
    C_AddOns = { DisableAddOn = function(name) disabled[#disabled + 1] = name end }
    M.reload(addon)
    check(#disabled == 0 and #XPTrackerLogger.GetLog() == oldCount, "no second migration on the next login")
end
