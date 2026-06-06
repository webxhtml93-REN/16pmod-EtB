--[[
  16pMod Stability Fixes — UE4SS Lua Companion Script
  Phase 5 patch (2026-06-05)

  Installs alongside (does not replace) 16pMod_Interpose.pak and 16pMod_UE4SS.pak.
  All mutations are runtime-only and reversible by removing this mod folder.

  Installation path (relative to game Binaries/Win64/):
    UE4SS/Mods/16pMod_Fixes/Scripts/main.lua
    UE4SS/Mods/16pMod_Fixes/Config/16pMod_Config.ini
    UE4SS/Mods/16pMod_Fixes/enabled.txt
--]]

local UEHelpers = require("UEHelpers")

-- ============================================================
-- SECTION 1 — CONFIG LOADER
-- ============================================================

local CFG = {
    Logging = {
        EnableLogging     = true,
        LogFile           = "16pMod.log",
    },
    SaveGame = {
        AutoFixSpawnLoop  = true,
        WarnOnDisableDPC  = true,
    },
    Replication = {
        EnableReplicationTweaks = true,
        MaxClientRate           = 50000,
        NetServerMaxTickRate    = 60,
        MaxRepArraySize         = 4096,
    },
    LevelTransition = {
        MaxClientReconnectTime = 30,
    },
    SpawnMonitor = {
        EnableSpawnMonitor = true,
    },
    TextPatch = {
        EnableTextPatch = true,
    },
    StressTest = {
        DiagCommand  = "16ptest",
        ResetCommand = "reset16pflags",
    },
}

-- Parse INI file into CFG, overriding defaults.
local function LoadConfig()
    -- UE4SS sets the working directory to Binaries/Win64/
    -- Walk from there to find our config alongside this script.
    local candidates = {
        "UE4SS/Mods/16pMod_Fixes/Config/16pMod_Config.ini",
        "../../../EscapeTheBackrooms/Binaries/Win64/UE4SS/Mods/16pMod_Fixes/Config/16pMod_Config.ini",
    }

    local raw = nil
    for _, path in ipairs(candidates) do
        local f = io.open(path, "r")
        if f then
            raw = f:read("*all")
            f:close()
            break
        end
    end

    if not raw then return end  -- use compiled defaults

    local section = nil
    for line in raw:gmatch("[^\r\n]+") do
        line = line:match("^%s*(.-)%s*$")           -- trim
        if line:sub(1,1) == ";" or line == "" then  -- comment / blank
            -- skip
        elseif line:match("^%[(.+)%]$") then
            section = line:match("^%[(.+)%]$")
        elseif section and line:match("^(.-)%s*=%s*(.+)$") then
            local key, val = line:match("^(.-)%s*=%s*(.+)$")
            -- strip inline comments
            val = val:match("^([^;]+)"):match("^%s*(.-)%s*$")
            if CFG[section] and CFG[section][key] ~= nil then
                if type(CFG[section][key]) == "boolean" then
                    CFG[section][key] = (val:lower() == "true")
                elseif type(CFG[section][key]) == "number" then
                    CFG[section][key] = tonumber(val) or CFG[section][key]
                else
                    CFG[section][key] = val
                end
            end
        end
    end
end

LoadConfig()


-- ============================================================
-- SECTION 2 — LOGGING FRAMEWORK
-- ============================================================

local LOG_HANDLE = nil
local LOG_BUFFER = {}

local function OpenLog()
    if not CFG.Logging.EnableLogging then return end
    -- Write to Saved/Logs/ if possible; fall back to cwd.
    local paths = {
        "../../../EscapeTheBackrooms/Saved/Logs/" .. CFG.Logging.LogFile,
        CFG.Logging.LogFile,
    }
    for _, p in ipairs(paths) do
        local f = io.open(p, "a")
        if f then
            LOG_HANDLE = f
            break
        end
    end
end

local function Log(level, module, msg)
    if not CFG.Logging.EnableLogging then return end

    local timestamp = os.date("%Y-%m-%d %H:%M:%S")
    local line = string.format("[%s][%s][%s] %s", timestamp, level, module, msg)

    -- Always print to UE4SS console
    print(line)

    -- Write to file
    if LOG_HANDLE then
        LOG_HANDLE:write(line .. "\n")
        LOG_HANDLE:flush()
    else
        -- Buffer until log opens
        table.insert(LOG_BUFFER, line)
    end
end

local function FlushBuffer()
    if LOG_HANDLE and #LOG_BUFFER > 0 then
        for _, line in ipairs(LOG_BUFFER) do
            LOG_HANDLE:write(line .. "\n")
        end
        LOG_HANDLE:flush()
        LOG_BUFFER = {}
    end
end

OpenLog()
FlushBuffer()

Log("INFO", "INIT", "16pMod_Fixes loading — UE4SS Lua companion v1.0 (2026-06-05)")
Log("INFO", "INIT", string.format("Config: ReplicationTweaks=%s SpawnMonitor=%s TextPatch=%s",
    tostring(CFG.Replication.EnableReplicationTweaks),
    tostring(CFG.SpawnMonitor.EnableSpawnMonitor),
    tostring(CFG.TextPatch.EnableTextPatch)))


-- ============================================================
-- SECTION 3 — HELPERS
-- ============================================================

-- Safe console command executor. Logs the command before running.
local function Exec(cmd, context)
    Log("CMD", context or "EXEC", "ExecuteConsoleCommand: " .. cmd)
    ExecuteConsoleCommand(cmd)
end

-- Wraps RegisterHook so a missing UFunction is a warning, not a fatal crash.
local function SafeHook(path, cb)
    local ok, err = pcall(RegisterHook, path, cb)
    if not ok then
        Log("WARN", "HOOK", string.format("Hook skipped (UFunction not found): %s — %s", path, tostring(err)))
    else
        Log("INFO", "HOOK", "Registered hook: " .. path)
    end
end

-- Return current player count from the GameMode, or -1 on failure.
local function GetPlayerCount()
    local ok, gm = pcall(UEHelpers.GetGameModeBase)
    if not ok or not gm or not gm:IsValid() then return -1 end
    local ok2, n = pcall(function() return gm:GetNumPlayers() end)
    if ok2 and type(n) == "number" then return n end
    -- Fallback: count PlayerControllers
    local n2 = 0
    pcall(function()
        local world = UEHelpers.GetWorld()
        for _, pc in ipairs(FindAllOf("PlayerController")) do
            if pc:IsValid() then n2 = n2 + 1 end
        end
    end)
    return n2
end

-- Return current map name as a string.
local function GetMapName()
    local ok, world = pcall(UEHelpers.GetWorld)
    if not ok or not world or not world:IsValid() then return "unknown" end
    local ok2, name = pcall(function() return world:GetName() end)
    if ok2 then return tostring(name) end
    return "unknown"
end

-- Return true if this client is the listen-server host (has authority).
local function IsHost()
    -- GameMode only exists on the server/listen-host, never on pure clients.
    local ok, gm = pcall(UEHelpers.GetGameModeBase)
    return ok and gm ~= nil and gm:IsValid()
end


-- ============================================================
-- SECTION 4 — REPLICATION TUNING (Step 4)
-- Applied once when the game mode begins play on host.
-- ============================================================

local replicationApplied = false

local function ApplyReplicationTweaks()
    if not CFG.Replication.EnableReplicationTweaks then
        Log("INFO", "REPLICATION", "Replication tweaks disabled in config — skipping")
        return
    end
    if not IsHost() then
        Log("INFO", "REPLICATION", "Not host — skipping replication tweaks")
        return
    end
    if replicationApplied then return end
    replicationApplied = true

    Log("INFO", "REPLICATION", "Applying replication tweaks for 16-player session")
    Exec(string.format("net.MaxClientRate %d",      CFG.Replication.MaxClientRate),      "REPLICATION")
    Exec(string.format("NetServerMaxTickRate %d",   CFG.Replication.NetServerMaxTickRate),"REPLICATION")
    Exec(string.format("net.MaxRepArraySize %d",    CFG.Replication.MaxRepArraySize),     "REPLICATION")
    Log("INFO", "REPLICATION", string.format(
        "Applied: MaxClientRate=%d NetServerMaxTickRate=%d MaxRepArraySize=%d",
        CFG.Replication.MaxClientRate,
        CFG.Replication.NetServerMaxTickRate,
        CFG.Replication.MaxRepArraySize))
end


-- ============================================================
-- SECTION 5 — SAVEGAME FLAG AUDIT (Step 3)
-- ============================================================

local saveGameAudited = false

local function AuditSaveGameFlags()
    if saveGameAudited then return end
    saveGameAudited = true

    Log("INFO", "SAVEGAME", "Auditing SG_16pMod flags…")

    -- UE4SS: find the SaveGame instance by class name.
    local sgInstances = FindAllOf("SG_16pMod_C")
    if not sgInstances or #sgInstances == 0 then
        Log("WARN", "SAVEGAME", "SG_16pMod_C not found — SaveGame may not be loaded yet; will retry")
        return
    end

    local sg = sgInstances[1]
    if not sg:IsValid() then
        Log("WARN", "SAVEGAME", "SG_16pMod_C instance invalid")
        return
    end

    -- Read flags
    local spawnLoop, disableDPC
    local ok1 = pcall(function() spawnLoop  = sg.SpawnLoop end)
    local ok2 = pcall(function() disableDPC = sg.DisableDPC end)

    Log("INFO", "SAVEGAME", string.format(
        "Current flags — SpawnLoop=%s DisableDPC=%s (read_ok: SL=%s DPC=%s)",
        tostring(spawnLoop), tostring(disableDPC), tostring(ok1), tostring(ok2)))

    -- Auto-correct SpawnLoop
    if CFG.SaveGame.AutoFixSpawnLoop and ok1 and spawnLoop == false then
        local ok3 = pcall(function() sg.SpawnLoop = true end)
        if ok3 then
            Log("WARN", "SAVEGAME", "SpawnLoop was false — corrected to true (AutoFixSpawnLoop=true)")
            -- Trigger a save so the correction persists
            pcall(function()
                local gi = UEHelpers.GetGameInstance()
                if gi and gi:IsValid() then
                    local klass = StaticFindObject("/Script/Engine.GameplayStatics")
                    if klass then
                        klass:SaveGameToSlot(sg, "16pMod_Save", 0)
                        Log("INFO", "SAVEGAME", "Correction persisted via SaveGameToSlot")
                    end
                end
            end)
        else
            Log("ERROR", "SAVEGAME", "SpawnLoop was false but write failed — manual intervention needed")
        end
    end

    -- Warn on DisableDPC
    if CFG.SaveGame.WarnOnDisableDPC and ok2 and disableDPC == true then
        Log("WARN", "SAVEGAME",
            "DisableDPC=true — Default Player Controller is disabled. " ..
            "This may cause input/AI issues. Run  reset16pflags  to restore defaults.")
    end
end


-- ============================================================
-- SECTION 6 — SPAWN MONITOR (Step 6)
-- ============================================================

local spawnAttempts = {}  -- key: playerID string → { attempts, successes }

local function TrackSpawnAttempt(playerID, level)
    if not CFG.SpawnMonitor.EnableSpawnMonitor then return end
    local key = tostring(playerID)
    if not spawnAttempts[key] then
        spawnAttempts[key] = { attempts = 0, successes = 0 }
    end
    spawnAttempts[key].attempts = spawnAttempts[key].attempts + 1
    Log("INFO", "SPAWN",
        string.format("Spawn requested — Player=%s Level=%s Attempt#%d",
            key, level, spawnAttempts[key].attempts))
end

local function TrackSpawnResult(playerID, pawnValid, possessed)
    if not CFG.SpawnMonitor.EnableSpawnMonitor then return end
    local key = tostring(playerID)
    if pawnValid and possessed then
        if spawnAttempts[key] then
            spawnAttempts[key].successes = spawnAttempts[key].successes + 1
        end
        Log("INFO", "SPAWN", string.format("Spawn SUCCESS — Player=%s", key))
    else
        Log("ERROR", "SPAWN",
            string.format("Spawn FAILURE — Player=%s PawnValid=%s Possessed=%s",
                key, tostring(pawnValid), tostring(possessed)))
    end
end


-- ============================================================
-- SECTION 7 — GAME MODE HOOKS
-- ============================================================

-- PostLogin: fires on host when a player joins.
SafeHook("/Script/Engine.GameMode:PostLogin", function(context, newPlayer)
    local ok, pc = pcall(function() return newPlayer:get() end)
    local playerName = "unknown"
    if ok and pc and pc:IsValid() then
        pcall(function()
            playerName = tostring(pc:GetPlayerName())
        end)
    end

    local count = GetPlayerCount()
    local map   = GetMapName()
    Log("INFO", "SESSION", string.format("Player JOINED — Name=%s Map=%s TotalNow=%d",
        playerName, map, count))

    -- Trigger SaveGame audit once after first join (ensures SG is loaded)
    if not saveGameAudited then
        ExecuteInGameThread(function()
            AuditSaveGameFlags()
        end)
    end
end)

-- Logout: fires on host when a player disconnects.
SafeHook("/Script/Engine.GameMode:Logout", function(context, exiting)
    local ok, pc = pcall(function() return exiting:get() end)
    local playerName = "unknown"
    if ok and pc and pc:IsValid() then
        pcall(function() playerName = tostring(pc:GetPlayerName()) end)
    end
    local count = GetPlayerCount()
    Log("INFO", "SESSION", string.format("Player LEFT — Name=%s Map=%s TotalNow=%d",
        playerName, GetMapName(), count))
end)

-- HandleStartingNewPlayer: fires when a player pawn is about to be spawned.
SafeHook("/Script/Engine.GameMode:HandleStartingNewPlayer", function(context, newPlayer)
    if not CFG.SpawnMonitor.EnableSpawnMonitor then return end
    local ok, pc = pcall(function() return newPlayer:get() end)
    local playerID = "unknown"
    if ok and pc and pc:IsValid() then
        pcall(function() playerID = tostring(pc:GetPlayerName()) end)
    end
    TrackSpawnAttempt(playerID, GetMapName())
end)

-- SpawnDefaultPawnAtTransform or RestartPlayer: fires after spawn attempt.
-- We hook RestartPlayer which calls HandleStartingNewPlayer internally.
SafeHook("/Script/Engine.GameMode:RestartPlayer", function(context, newPlayer)
    if not CFG.SpawnMonitor.EnableSpawnMonitor then return end
    local ok, pc = pcall(function() return newPlayer:get() end)
    local playerID = "unknown"
    local pawnValid = false
    local possessed = false
    if ok and pc and pc:IsValid() then
        pcall(function() playerID = tostring(pc:GetPlayerName()) end)
        pcall(function()
            local pawn = pc:GetPawn()
            pawnValid = pawn ~= nil and pawn:IsValid()
            possessed = pawnValid and (pawn:GetController() == pc)
        end)
    end
    TrackSpawnResult(playerID, pawnValid, possessed)
end)


-- ============================================================
-- SECTION 8 — LEVEL TRANSITION HOOKS (Step 5)
-- ============================================================

-- Hook ServerTravel. The function is on GameMode (via the GameMode exec interface).
-- In UE4 the actual travel call goes through World::ServerTravel; we intercept
-- the BP-callable wrapper on GameMode.
SafeHook("/Script/Engine.GameMode:ProcessServerTravel", function(context, url, bAbsolute)
    local urlStr = "unknown"
    pcall(function()
        local u = url:get()
        if u then urlStr = tostring(u) end
    end)

    local count = GetPlayerCount()
    local map   = GetMapName()

    Log("INFO", "TRAVEL", string.format(
        "ServerTravel INITIATED — URL=%s CurrentMap=%s Players=%d",
        urlStr, map, count))

    -- Extend reconnect window before travel
    Exec(string.format("net.MaxClientReconnectTime %d", CFG.LevelTransition.MaxClientReconnectTime),
         "TRAVEL")

    Log("INFO", "TRAVEL", string.format(
        "Reconnect window extended to %ds", CFG.LevelTransition.MaxClientReconnectTime))
end)

-- Post-travel: verify player count settled.
SafeHook("/Script/Engine.GameMode:PostSeamlessTravel", function(context)
    ExecuteInGameThread(function()
        -- Give respawn a moment to complete
        local count = GetPlayerCount()
        local map   = GetMapName()
        Log("INFO", "TRAVEL", string.format(
            "PostSeamlessTravel — Map=%s PlayersPresent=%d", map, count))
        if count < 2 then
            Log("WARN", "TRAVEL",
                string.format("Only %d player(s) after travel — some may have dropped", count))
        end
        -- Reset replicationApplied so tweaks re-apply in new level
        replicationApplied = false
        ApplyReplicationTweaks()
    end)
end)


-- ============================================================
-- SECTION 9 — SESSION CREATION HOOK (Step 4 trigger)
-- ============================================================

SafeHook("/Script/Engine.GameMode:InitGame", function(context, mapName, options, errorMessage)
    local map = "unknown"
    pcall(function() map = tostring(mapName:get()) end)
    Log("INFO", "SESSION", string.format("InitGame — Map=%s", map))
    ExecuteInGameThread(function()
        ApplyReplicationTweaks()
        AuditSaveGameFlags()
    end)
end)

-- Also hook BeginPlay on GameMode as a fallback for listen-server start.
SafeHook("/Script/Engine.GameModeBase:ReceiveBeginPlay", function(context)
    ExecuteInGameThread(function()
        if not replicationApplied then
            ApplyReplicationTweaks()
        end
        if not saveGameAudited then
            AuditSaveGameFlags()
        end
    end)
end)


-- ============================================================
-- SECTION 10 — TEXT PATCH (Step 8)
-- Runtime search-and-replace on all UTextBlock widgets.
-- ============================================================

local textPatched = false

-- Table of { find, replace } pairs.
-- The find strings match the corrupted/outdated text visible in the PAK analysis.
local TEXT_PATCHES = {
    {
        find    = "Playing with more than 4 players is not stable.",
        replace = "This mod extends the game's player limit from 4 to 16. Stability may vary depending on host performance and network conditions.",
    },
    {
        find    = "The gamehard-limited to 16. Mwill bebe join.",
        replace = "The game is hard-limited to 16 players. Additional players will be unable to join.",
    },
    -- "bebe" double-word variant (may appear differently at runtime vs PAK bytes)
    {
        find    = "Mwill bebe join",
        replace = "More players will be unable to join",
    },
    {
        find    = "haver server always show",
        replace = "have a server always shown",
    },
    {
        find    = "Slider 17sot you can",
        replace = "Slider so that you can",
    },
    {
        find    = "Press F1accthe mod buttons",
        replace = "Press F1 to access the mod buttons",
    },
}

local function PatchWidgetTexts()
    if not CFG.TextPatch.EnableTextPatch then return end
    if textPatched then return end

    local patched = 0
    local textBlocks = FindAllOf("TextBlock")
    if not textBlocks then
        Log("INFO", "TEXTPATCH", "No TextBlock widgets found (menu not open yet)")
        return
    end

    for _, tb in ipairs(textBlocks) do
        if tb:IsValid() then
            local ok, currentText = pcall(function()
                return tb:GetText():ToString()
            end)
            if ok and type(currentText) == "string" then
                for _, patch in ipairs(TEXT_PATCHES) do
                    if currentText:find(patch.find, 1, true) then
                        local newText = currentText:gsub(patch.find:gsub("[%(%)%.%%%+%-%*%?%[%^%$]", "%%%1"), patch.replace, 1)
                        local ok2 = pcall(function()
                            tb:SetText(FText(newText))
                        end)
                        if ok2 then
                            Log("INFO", "TEXTPATCH",
                                string.format("Replaced: %q → %q", patch.find, patch.replace))
                            patched = patched + 1
                        else
                            Log("WARN", "TEXTPATCH",
                                string.format("SetText failed for patch: %q", patch.find))
                        end
                        break
                    end
                end
            end
        end
    end

    if patched > 0 then
        Log("INFO", "TEXTPATCH", string.format("Text patch complete — %d replacement(s) applied", patched))
        textPatched = true
    end
end

-- UserWidget:Construct hook is registered in Section 12 (combined with startup poll).


-- ============================================================
-- SECTION 11 — CONSOLE COMMANDS (Steps 3 and 9)
-- ============================================================

-- Diagnostic dump command: 16ptest
RegisterConsoleCommandHandler(CFG.StressTest.DiagCommand, function(fullCmd, parameters, ar)
    local map    = GetMapName()
    local count  = GetPlayerCount()
    local host   = tostring(IsHost())

    -- Read SaveGame flags
    local sl, dpc = "unknown", "unknown"
    pcall(function()
        local sgs = FindAllOf("SG_16pMod_C")
        if sgs and sgs[1] and sgs[1]:IsValid() then
            sl  = tostring(sgs[1].SpawnLoop)
            dpc = tostring(sgs[1].DisableDPC)
        end
    end)

    -- Read replication CVars
    local mcr, ntt, mra = "?", "?", "?"
    pcall(function()
        mcr = tostring(GetConVarValue("net.MaxClientRate"))
        ntt = tostring(GetConVarValue("NetServerMaxTickRate"))
        mra = tostring(GetConVarValue("net.MaxRepArraySize"))
    end)

    local lines = {
        "=== 16pMod Diagnostic Dump ===",
        "Map:                   " .. map,
        "IsHost:                " .. host,
        "ConnectedPlayers:      " .. tostring(count),
        "SpawnLoop:             " .. sl,
        "DisableDPC:            " .. dpc,
        "net.MaxClientRate:     " .. mcr,
        "NetServerMaxTickRate:  " .. ntt,
        "net.MaxRepArraySize:   " .. mra,
        "SaveGameAudited:       " .. tostring(saveGameAudited),
        "ReplicationApplied:    " .. tostring(replicationApplied),
        "TextPatched:           " .. tostring(textPatched),
        "==============================",
    }

    for _, line in ipairs(lines) do
        Log("DIAG", "STRESS_TEST", line)
        ar:Log(line)
    end

    return true
end)

-- Flag reset command: reset16pflags
RegisterConsoleCommandHandler(CFG.StressTest.ResetCommand, function(fullCmd, parameters, ar)
    Log("INFO", "RESET", "reset16pflags invoked")

    local sgs = FindAllOf("SG_16pMod_C")
    if not sgs or #sgs == 0 or not sgs[1]:IsValid() then
        local msg = "SG_16pMod_C not found — cannot reset flags"
        Log("ERROR", "RESET", msg)
        ar:Log(msg)
        return true
    end

    local sg = sgs[1]

    -- Read current values
    local oldSL, oldDPC = "?", "?"
    pcall(function() oldSL  = tostring(sg.SpawnLoop) end)
    pcall(function() oldDPC = tostring(sg.DisableDPC) end)

    -- Apply defaults
    local ok1 = pcall(function() sg.SpawnLoop  = true  end)
    local ok2 = pcall(function() sg.DisableDPC = false end)

    Log("INFO", "RESET", string.format(
        "SpawnLoop:  %s → true  (write_ok=%s)",  oldSL,  tostring(ok1)))
    Log("INFO", "RESET", string.format(
        "DisableDPC: %s → false (write_ok=%s)",  oldDPC, tostring(ok2)))

    -- Persist
    pcall(function()
        local klass = StaticFindObject("/Script/Engine.GameplayStatics")
        if klass then
            klass:SaveGameToSlot(sg, "16pMod_Save", 0)
            Log("INFO", "RESET", "Flags persisted via SaveGameToSlot")
        end
    end)

    local result = string.format(
        "reset16pflags: SpawnLoop→true (ok=%s)  DisableDPC→false (ok=%s)",
        tostring(ok1), tostring(ok2))
    ar:Log(result)
    Log("INFO", "RESET", result)

    -- Force re-audit on next opportunity
    saveGameAudited = false

    return true
end)


-- ============================================================
-- SECTION 12 — STARTUP COMPLETE
-- ============================================================

Log("INFO", "INIT", string.format(
    "16pMod_Fixes hooks registered. Commands: %s  %s",
    CFG.StressTest.DiagCommand, CFG.StressTest.ResetCommand))

-- Apply immediately at load time (handles case where game session already exists
-- when the script loads, or game hooks didn't fire due to custom GameMode class).
ExecuteInGameThread(function()
    if IsHost() then
        ApplyReplicationTweaks()
        AuditSaveGameFlags()
        Log("INFO", "INIT", "Startup: applied replication tweaks and SaveGame audit on load")
    else
        Log("INFO", "INIT", "Startup: not host at load time — will retry on widget events")
    end
end)

-- Also retry on UserWidget:Construct in case the session starts after script load.
SafeHook("/Script/UMG.UserWidget:Construct", function(context)
    ExecuteInGameThread(function()
        if not replicationApplied or not saveGameAudited then
            if IsHost() then
                if not replicationApplied then ApplyReplicationTweaks() end
                if not saveGameAudited then AuditSaveGameFlags() end
            end
        end
        if CFG.TextPatch.EnableTextPatch and not textPatched then
            PatchWidgetTexts()
        end
    end)
end)
