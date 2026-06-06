# Nexus Mods Release Description — 16p Max Lobby

---

## About This Mod

Raises the Escape the Backrooms lobby player limit from **4 to 16 players** and adds
administrative tools for the host. Designed for group sessions, community events, and
anyone who wants to explore the backrooms with more than four friends.

---

## Features

- **16-player lobby** — host sessions with up to 16 players
- **Host admin panel** — press F1 to access mod controls in-game
- **Replication tuning** — automatically raises network limits for large sessions
  (MaxClientRate, server tick rate, replication array size)
- **Extended reconnect window** — 30-second reconnect grace period on level transitions
- **Session diagnostics** — type `16ptest` in the console to dump live session state
- **SaveGame stability** — monitors and corrects SpawnLoop flag on session start

---

## Requirements

All three of the following must be installed before using this mod:

| Dependency | Link |
|------------|------|
| Interpose Mod Loader | https://www.nexusmods.com/escapethebackrooms/mods/7 |
| UE4SS Fork for ETB | https://www.nexusmods.com/escapethebackrooms/mods/138 |

Players who are **joining** (not hosting) only need the two 16pMod PAK files.

---

## Installation

1. Download and install [Interpose Mod Loader](https://www.nexusmods.com/escapethebackrooms/mods/7)
2. Download and install [UE4SS Fork for ETB](https://www.nexusmods.com/escapethebackrooms/mods/138)
3. Download this mod
4. Copy `16pMod_Interpose.pak` and `16pMod_UE4SS.pak` into:
   ```
   EscapeTheBackrooms\Binaries\Win64\
   ```
5. Launch the game
6. Press **F1** to confirm the mod panel appears

Full step-by-step guide with screenshots: see `INSTALL.html` included in the download.

---

## Known Issues

- **EOS voice quality** above 8 simultaneous players may degrade. This is an
  Epic Online Services limitation and cannot be addressed by a mod.
- **Level transitions** with 16 players are network-intensive. Host stability depends
  on the host's upload speed. A wired connection is recommended for 12+ players.
- The SpawnLoop and DisableDPC SaveGame flags are only readable in-session (not at
  the main menu). This is expected behaviour.

---

## Support

If you encounter a problem:

1. Open the UE4SS console (`~` key) and run `16ptest`
2. Screenshot the output
3. Attach `Binaries\Win64\ue4ss\UE4SS.log`
4. Post in the comments with both files attached

Common issues and solutions are covered in `TROUBLESHOOTING.md` included in the download.

---

## Credits

**Original mod:** Reokin
**Stability patch and documentation:** Osamu_Ren
**Interpose framework:** Interpose team — https://www.nexusmods.com/escapethebackrooms/mods/7
**UE4SS:** UE4SS contributors — https://www.nexusmods.com/escapethebackrooms/mods/138

---

## Changelog

**v1.0** — Original release by Reokin
- 16-player lobby support
- F1 host admin panel

**v1.0 + Stability Patch (2026-06-05)**
- Added replication tuning (net.MaxClientRate 50000 / tick 60 / array 4096)
- Added SaveGame flag audit on session start
- Added `16ptest` and `reset16pflags` console commands
- Extended ServerTravel reconnect window to 30 seconds
- Fixed corrupted UI text strings
- Added session logging to `Saved\Logs\16pMod.log`
- Original PAK files unchanged
