# Installation Guide — 16p Max Lobby

This guide assumes you have never installed a mod for Escape the Backrooms before.
Read every step before you start.

---

## Before You Begin

Locate your game folder. The default path is:

```
C:\Program Files (x86)\Steam\steamapps\common\Escape The Backrooms\EscapeTheBackrooms
```

You can find it quickly in Steam:
1. Right-click **Escape the Backrooms** in your Steam library
2. Click **Manage → Browse local files**

This opens the correct folder. Keep it open — you will copy files here in Step 5.

---

## Step 1 — Download Interpose Mod Loader

**Download:** https://www.nexusmods.com/escapethebackrooms/mods/7

Interpose is the mod loader that allows Blueprint mods (like 16pMod) to run in Escape the Backrooms.

1. Go to the link above
2. Click **Files → Manual Download**
3. Save the ZIP to your Downloads folder

---

## Step 2 — Download UE4SS Fork for ETB

**Download:** https://www.nexusmods.com/escapethebackrooms/mods/138

UE4SS is a scripting system for Unreal Engine games. The ETB fork is a build made specifically for this game.

1. Go to the link above
2. Click **Files → Manual Download**
3. Save the ZIP to your Downloads folder

---

## Step 3 — Download 16p Max Lobby

**Download:** https://www.nexusmods.com/escapethebackrooms/mods/22

This is the main mod that raises the lobby size to 16 players.

1. Go to the link above
2. Click **Files → Manual Download**
3. Save the ZIP to your Downloads folder

---

## Step 4 — Extract All Archives

Extract each ZIP you downloaded. You can right-click each one and choose **Extract All** in Windows.

You should now have three extracted folders in your Downloads.

---

## Step 5 — Copy Files Into the Game Folder

This is the only step that requires care. Match each file to its correct destination.

### 5a — Install UE4SS

From the UE4SS extracted folder, copy everything into:

```
EscapeTheBackrooms\Binaries\Win64\
```

After copying, this folder should contain files including:
```
Binaries\Win64\
├── UE4SS.dll
├── UE4SS-settings.ini
├── ue4ss\
│   └── Mods\
└── ...
```

### 5b — Install Interpose Mod Loader

From the Interpose extracted folder, copy `Interpose_P.pak` into:

```
EscapeTheBackrooms\Binaries\Win64\
```

The same folder as UE4SS.

### 5c — Install 16pMod

From the 16pMod extracted folder, copy the two PAK files into:

```
EscapeTheBackrooms\Binaries\Win64\
```

The files are named:
- `16pMod_Interpose.pak`
- `16pMod_UE4SS.pak`

Your `Binaries\Win64\` folder should now look like this:

```
Binaries\Win64\
├── Interpose_P.pak
├── 16pMod_Interpose.pak
├── 16pMod_UE4SS.pak
├── UE4SS.dll
├── UE4SS-settings.ini
├── ue4ss\
│   └── Mods\
└── EscapeTheBackrooms.exe  (already there)
```

---

## Step 6 — Launch the Game

Start Escape the Backrooms normally through Steam.

---

## Step 7 — Verify Installation

Once the main menu loads, press **F1**.

A mod panel should appear. If you see the 16pMod interface, installation is complete.

To run a diagnostic, press **`** (tilde) to open the UE4SS console and type:

```
16ptest
```

You should see a diagnostic dump appear on screen. `ReplicationApplied: true` confirms the network tweaks are active when hosting.

---

## Folder Structure Reference

### Clean game install (no mods)

```
Escape The Backrooms\
└── EscapeTheBackrooms\
    ├── Binaries\
    │   └── Win64\
    │       └── EscapeTheBackrooms.exe
    ├── Content\
    └── ...
```

### After installing UE4SS

```
EscapeTheBackrooms\
└── Binaries\
    └── Win64\
        ├── EscapeTheBackrooms.exe
        ├── UE4SS.dll
        ├── UE4SS-settings.ini
        └── ue4ss\
            └── Mods\
```

### After installing Interpose

```
Binaries\Win64\
├── Interpose_P.pak
├── UE4SS.dll
└── ue4ss\
```

### After installing 16pMod (final state)

```
Binaries\Win64\
├── Interpose_P.pak
├── 16pMod_Interpose.pak
├── 16pMod_UE4SS.pak
├── UE4SS.dll
├── UE4SS-settings.ini
└── ue4ss\
    └── Mods\
```

---

## Uninstalling

To remove the mod:
1. Delete `16pMod_Interpose.pak` and `16pMod_UE4SS.pak` from `Binaries\Win64\`

To remove everything including UE4SS and Interpose:
1. Delete `Interpose_P.pak`, `UE4SS.dll`, `UE4SS-settings.ini`, and the `ue4ss\` folder from `Binaries\Win64\`

The base game files are never modified and do not need to be restored.
