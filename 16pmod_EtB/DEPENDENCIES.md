# Dependencies — 16p Max Lobby

16p Max Lobby requires two dependencies. Both are free and available on Nexus Mods.
Install them before installing 16pMod.

---

## 1. Interpose Mod Loader

**Download:** https://www.nexusmods.com/escapethebackrooms/mods/7

**What it is:**
Interpose is a Blueprint mod loader for Escape the Backrooms. It allows PAK-based mods
to inject into the game without modifying any base game files.

**Why 16pMod needs it:**
The `16pMod_Interpose.pak` file is a Blueprint mod. Without Interpose, the game ignores
extra PAK files placed in the Binaries folder.

**What it installs:**
A single file: `Interpose_P.pak` in `Binaries\Win64\`

**Does it affect other mods?**
Interpose is a general-purpose loader. It is compatible with other Interpose-based mods.

---

## 2. UE4SS Fork for Escape the Backrooms

**Download:** https://www.nexusmods.com/escapethebackrooms/mods/138

**What it is:**
UE4SS (Universal Unreal Engine 4 Scripting System) is an open-source scripting layer
for UE4 games. This is a build compiled specifically for Escape the Backrooms.

**Why 16pMod needs it:**
The `16pMod_UE4SS.pak` file contains UE4SS Lua scripts. UE4SS must be present to
execute them. UE4SS also provides the in-game console (`~` key) and the cheat manager
that the mod's F1 panel relies on.

**What it installs:**
Several files in `Binaries\Win64\`, including `UE4SS.dll`, `UE4SS-settings.ini`,
and a `ue4ss\` folder containing the mod runtime.

**Does it affect game stability?**
The ETB-specific build is tuned for this game. It has been tested against the current
game version. UE4SS can be fully removed by deleting its files if needed.

---

## Dependency Installation Order

Install in this order to avoid issues:

```
1. UE4SS         →  Binaries\Win64\
2. Interpose     →  Binaries\Win64\
3. 16pMod PAKs   →  Binaries\Win64\
```

All three go into the same folder. There is no configuration required.

---

## Do Other Players Need the Dependencies?

| Component | Host | Players joining |
|-----------|------|-----------------|
| UE4SS | Required | Not required |
| Interpose | Required | Not required |
| 16pMod PAKs | Required | Required |

Players who are joining (not hosting) only need the two 16pMod PAK files.
They do not need UE4SS or Interpose unless they plan to host themselves.
