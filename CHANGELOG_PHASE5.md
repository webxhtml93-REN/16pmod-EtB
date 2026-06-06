# 16pMod Phase 5 — Stability Patch Changelog

**Branch:** fix/16player-stability  
**Date:** 2026-06-05  
**Scope:** UE4SS Lua companion mod + config injection + integrity tooling  
**Author:** Phase 5 patch

---

## Baseline (pre-patch)

| File | Size | SHA-256 |
|---|---|---|
| 16pMod_Interpose.pak | 16 507 B | c8f87b46a5be71bd0951f518a093d2778b10c40967af6c62801e042af11e79dc |
| 16pMod_UE4SS.pak | 12 574 B | 6857569c6ae73a162af2057e6ebbeae499928a05b954801369fdadfbfad5b055 |

**Original mod version:** 16p Mod (Interpose) — author Reokin  
**Engine:** Unreal Engine 4.27 (PAK v11)  
**No original source .pak files were modified.**

---

## New Files Added

### `mod_workspace/16pMod_Fixes/` — UE4SS Lua Companion Mod

Install path: `{GameDir}/EscapeTheBackrooms/Binaries/Win64/UE4SS/Mods/16pMod_Fixes/`

| File | Purpose |
|---|---|
| `Scripts/main.lua` | All runtime fixes (Steps 2–9) |
| `Config/16pMod_Config.ini` | Runtime configuration knobs |
| `enabled.txt` | UE4SS mod enabler marker |

### `mod_workspace/verify_shared_v3.py` — Step 7 integrity tool
### `mod_workspace/parse_pak_v11.py` — PAK v11 parser (dev tool)

---

## Step-by-Step Changes

### Step 1 — Branch and backup
- Branch `fix/16player-stability` created.
- Pre-patch SHA-256 hashes recorded above.

### Step 2 — Logging framework (`main.lua` §2)
- `Log(level, module, msg)` function writes to `Saved/Logs/16pMod.log` with timestamp.
- Buffer queued until file handle opens.
- Every subsequent fix writes through this logger.

### Step 3 — SaveGame flag audit (`main.lua` §5)
- On `GameMode:InitGame` and `GameMode:ReceiveBeginPlay`: load `SG_16pMod_C`.
- If `SpawnLoop == false`: set to `true`, persist via `SaveGameToSlot`, log correction.
- If `DisableDPC == true`: log warning only (do **not** auto-change).
- Console command `reset16pflags`: restores `SpawnLoop=true`, `DisableDPC=false`, persists, logs.

### Step 4 — Replication tuning (`main.lua` §4, `16pMod_Config.ini`)
- Applied on host at `InitGame` / `ReceiveBeginPlay` (once per session).
- Re-applied after each `PostSeamlessTravel`.
- Values (configurable via INI):

| CVar | Default (vanilla) | Patched value |
|---|---|---|
| `net.MaxClientRate` | 15 000 | 50 000 |
| `NetServerMaxTickRate` | 30 | 60 |
| `net.MaxRepArraySize` | 2048 | 4096 |

### Step 5 — Level transition stability (`main.lua` §8)
- Hook `GameMode:ProcessServerTravel`: log level, player count, then exec `net.MaxClientReconnectTime 30`.
- Hook `GameMode:PostSeamlessTravel`: log post-travel player count; warn if < 2.

### Step 6 — Spawn monitor (`main.lua` §6–7)
- Tracks per-player spawn attempts and success/failure via `HandleStartingNewPlayer` + `RestartPlayer` hooks.
- Logs `PlayerID`, `Level`, `Attempt#`, `PawnValid`, `Possessed`.

### Step 7 — Shared asset integrity (`verify_shared_v3.py`)
**Result: IDENTICAL — no action needed.**

| Asset | Interpose SHA-256 | UE4SS SHA-256 | Verdict |
|---|---|---|---|
| DA_16pMod_Shared_Interpose.uasset | 90d1971ad63e0ee1… | 90d1971ad63e0ee1… | ✅ IDENTICAL |
| DA_16pMod_Shared_Interpose.uexp | d09c9a05180a09cb… | d09c9a05180a09cb… | ✅ IDENTICAL |
| DA_16pMod_Shared_UE4SS.uasset | 69c5fd9e088f6117… | 69c5fd9e088f6117… | ✅ IDENTICAL |
| DA_16pMod_Shared_UE4SS.uexp | cd4671e9d981aca1… | cd4671e9d981aca1… | ✅ IDENTICAL |
| SG_16pMod.uasset | f5929987ae681a22… | f5929987ae681a22… | ✅ IDENTICAL |
| SG_16pMod.uexp | 3ed01ea50265a766… | 3ed01ea50265a766… | ✅ IDENTICAL |

### Step 8 — Runtime text patch (`main.lua` §10)
Replaces malformed UI strings at runtime via widget TextBlock scanning:

| Original (corrupted) | Replacement |
|---|---|
| "Playing with more than 4 players is not stable." | "This mod extends the game's player limit from 4 to 16. Stability may vary depending on host performance and network conditions." |
| "The gamehard-limited to 16. Mwill bebe join." | "The game is hard-limited to 16 players. Additional players will be unable to join." |
| "Slider 17sot you can haver server always show" | "Slider so that you can have a server always shown" |
| "Press F1accthe mod buttons" | "Press F1 to access the mod buttons" |

Patch retries on each `UserWidget:Construct` event until all replacements land.

### Step 9 — Stress test command (`main.lua` §11)
- `16ptest` — dumps connected players, map, host status, SpawnLoop, DisableDPC,
  all three replication CVars, and patch state to screen + log.
- `reset16pflags` — resets SaveGame flags to defaults, persists, logs.

### Step 10 — Validation test matrix
See **Test Matrix** section below.

---

## Remaining Risks

| Risk | Probability | Notes |
|---|---|---|
| One player drops on level transition | Medium | Reconnect window extended to 30s; may not be enough for slow connections |
| EOS RTC voice degradation > 8 players | High | Not addressed; no mod-side override available without EOS API changes |
| SpawnLoop still depends on original BP logic | Low | Patch only resets the flag; does not fix underlying BP spawn code |
| DisableDPC state unknown — not auto-reset | Low | Requires manual `reset16pflags` if causing issues |
| Replication tweaks not applied on clients | N/A | By design — clients do not need server-side CVars |
| PAK files unchanged; original bugs in BP code remain | Present | Source blueprints not available for rebuild |

---

## Test Matrix

Tests to be run with the companion mod installed. Mark PASS / FAIL / WARN.

| # | Test | Expected | Result |
|---|---|---|---|
| 1 | Host creates lobby (16pMod installed) | Session created, log shows `InitGame`, replication tweaks applied | — |
| 2 | Players 2–4 join | All join, spawn, log shows `Player JOINED` × 3 | — |
| 3 | Players 5–8 join | All join and spawn | — |
| 4 | Players 9–12 join | All join and spawn | — |
| 5 | Players 13–16 join | All join; `SpawnLoop` fires if any spawn fails | — |
| 6 | Mid-session join (slot open) | Player joins, spawns, log records attempt + success | — |
| 7 | Death and respawn | `RestartPlayer` fires, spawn result logged | — |
| 8 | Reconnect after drop | Rejoin succeeds within reconnect window | — |
| 9 | ServerTravel (level change) | Log shows travel warning + reconnect extension; player count verified post-travel | — |
| 10 | Return to lobby | All players returned to `MainMenuMap` | — |
| DIAG | Run `16ptest` command | All fields populated in log and on screen | — |
| RESET | Run `reset16pflags` command | SpawnLoop→true, DisableDPC→false, persisted | — |

---

## Reverting This Patch

Remove `UE4SS/Mods/16pMod_Fixes/` from the game's Binaries/Win64 directory.  
Original `.pak` files are **unmodified**. No other files were changed.
