# Troubleshooting — 16p Max Lobby

---

## Startup Verification Checklist

Run through this list after installing before reporting an issue.

| Check | How to verify |
|-------|--------------|
| ✓ UE4SS loaded | Press tilde (`~`) in-game. A console window appears. |
| ✓ Interpose loaded | Press **F1** in-game. A mod panel appears. |
| ✓ 16pMod loaded | The F1 panel shows 16pMod options. |
| ✓ F1 menu available | Admin buttons are visible and clickable. |
| ✓ Lobby shows 16 slots | Host a game — the lobby supports up to 16 players. |

If any check fails, find the matching section below.

---

## F1 Menu Missing

The F1 menu is provided by Interpose. If it doesn't appear:

**Check 1 — Is Interpose installed?**
Verify `Interpose_P.pak` exists at:
```
EscapeTheBackrooms\Binaries\Win64\Interpose_P.pak
```

**Check 2 — Is the file in the right folder?**
It must be in `Binaries\Win64\`, not in a subfolder.

**Check 3 — Is UE4SS installed?**
Interpose requires UE4SS. Verify `UE4SS.dll` is in `Binaries\Win64\`.

**Check 4 — Press tilde first**
Some users find UE4SS must initialise before the F1 key binds. Press `~`, close the console, then try F1.

---

## UE4SS Console Does Not Open

Press `~` (tilde), `,` (comma), or `F10` — any of these should open the UE4SS console.

**If none work:**

- Verify `UE4SS.dll` is in `Binaries\Win64\`
- Verify `UE4SS-settings.ini` is also in `Binaries\Win64\`
- Check `ue4ss\UE4SS.log` for errors

---

## 16pMod Does Not Load (F1 panel missing mod options)

**Check 1 — Both PAK files present**
Verify both files exist in `Binaries\Win64\`:
- `16pMod_Interpose.pak`
- `16pMod_UE4SS.pak`

**Check 2 — Correct folder**
PAK files must be in `Binaries\Win64\`, not in `Content\Paks\` or anywhere else.

**Check 3 — Run diagnostic**
Open the UE4SS console (`~`) and type:
```
16ptest
```
If output appears, the mod is loaded. If "command not recognized", the UE4SS component failed to load — check `ue4ss\UE4SS.log` for errors.

---

## Players Cannot Join

**Mixed mod versions**
All players must have the same version of 16pMod installed. The host and all joiners must match.

**Host missing a dependency**
The host must have all three components installed (Interpose, UE4SS, 16pMod). Players joining only need the 16pMod PAK files.

**EOS session issue**
Epic Online Services occasionally fails to register sessions with non-default player counts. Try:
1. Return to main menu
2. Wait 30 seconds
3. Create a new lobby

---

## Only 4 Players Visible in Lobby

**Mod failed to load**
Press F1. If the 16pMod panel is absent, the mod isn't running. Reinstall following [INSTALLATION_GUIDE.md](INSTALLATION_GUIDE.md).

**Wrong PAK location**
PAK files must be in `Binaries\Win64\`. Moving them to `Content\Paks\` will not work.

**Dependency load order**
UE4SS must load before Interpose, and Interpose before the 16pMod PAKs. This happens automatically if all files are in `Binaries\Win64\`.

---

## Crashes During Level Change

Level transitions with 16 players are network-intensive. The mod extends the reconnect window to 30 seconds to help players rejoin.

**If players drop consistently:**
- Ensure the host has a stable upload connection (10+ Mbps recommended for 16 players)
- The host should not be on Wi-Fi
- Reduce player count to 8–12 if instability persists

**If the host crashes:**
- Check `ue4ss\UE4SS.log` for the last logged event before the crash
- Report the log contents on the mod page

**Version mismatch**
Ensure all players are on the same game version and the same mod version.

---

## Log File Locations

For bug reports, attach the relevant log files:

| Log | Location |
|-----|----------|
| UE4SS main log | `Binaries\Win64\ue4ss\UE4SS.log` |
| 16pMod companion log | `Saved\Logs\16pMod.log` (created after first host session) |
| Game log | `Saved\Logs\EscapeTheBackrooms.log` |

---

## Still Stuck?

1. Run `16ptest` in the UE4SS console and screenshot the output
2. Attach `ue4ss\UE4SS.log`
3. Post in the mod comments on Nexus: https://www.nexusmods.com/escapethebackrooms/mods/22
