# Changelog — 16p Max Lobby

---

## v1.0 — Initial Release

**Original mod by Reokin**

- Raises lobby player limit from 4 to 16
- Adds host admin panel (F1)
- SpawnLoop and DisableDPC SaveGame flags for session management
- Blueprint implementation via Interpose + UE4SS dual-PAK architecture

---

## v1.0 + Stability Patch (2026-06-05)

**Companion mod: 16pMod_Fixes (UE4SS Lua)**

This patch adds a UE4SS Lua companion mod that runs alongside the original PAK files.
The original PAK files are not modified.

### Added

**Replication tuning**
Applied automatically when hosting. Raises network limits for 16-player sessions:

| CVar | Default | Patched |
|------|---------|---------|
| `net.MaxClientRate` | 15,000 | 50,000 |
| `NetServerMaxTickRate` | 30 | 60 |
| `net.MaxRepArraySize` | 2,048 | 4,096 |

**SaveGame flag audit**
On session start, checks that `SpawnLoop` is enabled and `DisableDPC` is in a known
state. Logs any correction it makes.

**Level transition stability**
Extends `net.MaxClientReconnectTime` to 30 seconds before each ServerTravel, giving
players more time to reconnect after a map change.

**Diagnostic command**
`16ptest` — type in the UE4SS console (`~`) while hosting to dump session state,
SaveGame flags, and active CVar values.

**Flag reset command**
`reset16pflags` — resets `SpawnLoop` to true and `DisableDPC` to false if a session
gets into a bad state.

**Runtime text corrections**
Fixes several corrupted UI strings present in the original PAK:
- "Playing with more than 4 players is not stable." → corrected description
- Malformed slider/button labels → corrected text

**Logging**
All mod activity is written to `Saved\Logs\16pMod.log` for host-side diagnostics.

### Not changed

- Original `16pMod_Interpose.pak` — unmodified
- Original `16pMod_UE4SS.pak` — unmodified
- Any base game files — unmodified

### Known limitations

- SaveGame flags (`SpawnLoop`, `DisableDPC`) only become readable once the game's
  Blueprint has loaded the SaveGame object. This happens in-session, not at the menu.
- Hook-based event logging (player join/leave, spawn tracking) is inactive because
  the game uses a custom GameMode class path not covered by the base Engine hooks.
  Replication tweaks and console commands are unaffected.
- EOS RTC voice quality above 8 players is not addressed (no mod-side API access).
