# Hytale Mods

Homemade mods for Hytale 0.8, each with a ready-to-use file to download and its source code.

<!-- MODS -->
| Category | Mod | What it does | Status | Download |
| --- | --- | --- | --- | --- |
| Vehicles | [Sports Car](mods/sportwagen) | A red sports car you can drive around the world. | New, not yet tested in the game | [Sportwagen-1.0.0.zip](docs/downloads/Sportwagen-1.0.0.zip) |
| Vehicles | [Tractor](mods/traktor) | A green tractor with huge rear wheels that chugs along at a relaxed pace. | New, not yet tested in the game | [Traktor-1.0.0.zip](docs/downloads/Traktor-1.0.0.zip) |
| Vehicles | [Mech](mods/mech) | A combat mech more than three blocks tall that you can climb into, with four weapons and a jet jump. | Tested in the game, except the new way to get out in 1.2.0 | [Mech-1.2.0.zip](docs/downloads/Mech-1.2.0.zip) |
| Vehicles | [Flying Mech](mods/flugmech) | A mech with wings and thrusters: climb in, fly freely and fire lasers, rockets and bombs. | New, not yet tested in the game | [Flugmech-1.0.0.jar](docs/downloads/Flugmech-1.0.0.jar) |
| Weapons | [Laser Blaster](mods/laserblaster) | A powerful laser weapon that needs no ammo. | Tested in the game | [Laserblaster-1.0.0.zip](docs/downloads/Laserblaster-1.0.0.zip) |
| Worlds and landscapes | [Race Track](mods/rennstrecke) | A world of its own with a race track, high mountains, waterfalls, fields and a big villa with a pool and palm trees. | New, not yet tested in the game | [Rennstrecke-1.0.0.zip](docs/downloads/Rennstrecke-1.0.0.zip) |
| Worlds and landscapes | [Mech Arena](mods/mecharena) | A world of its own with a big arena: get into the Mech and fight 10 waves of robots. Every wave you clear earns you a badge. | New, not yet tested in the game | [MechArena-1.0.0.jar](docs/downloads/MechArena-1.0.0.jar) |
| Worlds and landscapes | [Castle Defense](mods/towerdefense) | A tower defense world: three waves of enemies march on your castle. Place knights, archers and wizards anywhere on the field, block the way and send the enemies on a detour. | New, not yet tested in the game | [TowerDefense-1.0.1.jar](docs/downloads/TowerDefense-1.0.1.jar) |
| Devices for your base | [Mod Spawner](mods/modspawner) | A device for your base that gives you items from all your mods, no Creative Mode needed. | New, not yet tested in the game | [ModSpawner-1.0.0.jar](docs/downloads/ModSpawner-1.0.0.jar) |
<!-- /MODS -->

**The easiest way:** use the [download page](https://dixi1989.github.io/hytale-buddy/). On Steam Deck and Linux PCs, this command shows all mods so you can install, update and remove them:

```bash
curl -fsSL https://raw.githubusercontent.com/dixi1989/hytale-buddy/main/docs/installieren.sh | bash
```

You only need it once. After that, the "Hytale-Mods" launcher is on your desktop and in the start menu. It fetches its latest version every time. To install everything without questions, use `| bash -s -- --alle`. If you like, the launcher is also added to your Steam library, where it works with a controller in Big Picture Mode and Gaming Mode. The mod manager itself is in German.

**Download a single mod:** click the file in the table, then the "Download raw file" icon on the right. Do not unpack the file.

**Install by hand:** put the file into Hytale's `UserData/Mods` folder and tick the mod in the settings of your world.

## What is where?

Folder and file names are German. The installed mod manager relies on some of them, so please do not rename them.

| Folder | Contents |
| --- | --- |
| `mods/<mod>/inhalt/` | The mod itself, exactly as Hytale reads it |
| `mods/<mod>/mod.json` | Texts and colors for the download page |
| `mods/<mod>/quellen/` | Scripts that generate and check models, textures, sounds and game data |
| `docs/` | The download page with the finished files |
| `docs/installieren.sh` | The mod manager for Steam Deck and Linux PC, reads `docs/downloads/katalog.txt` |
| `docs/grossbild.py` | Its large view for Big Picture Mode, with controller support |
| `docs/steam/` | Artwork for the Steam library entry, drawn by `werkzeuge/steambilder.py` |
| `werkzeuge/` | Tools that build the mod files, preview images and the download page |

The scripts in `quellen/` are working scripts with German comments, mostly with fixed paths (`/home/user/build`). You do not need them to build the finished files or the page.

## Add a new mod

1. Create the folder `mods/<name>/`, put the mod into `inhalt/` and write a `mod.json` modeled on the other mods. All texts in it are English, except two optional ones that the German mod manager shows: `"name_de"` is the German name, if it differs from `"name"`, and `"vor_entfernen"` is a hint shown before the mod is removed. `"kategorie"` is `fahrzeuge` (vehicles), `waffen` (weapons), `welten` (worlds) or `geraete` (devices). Add more categories to `KATEGORIEN` at the top of `werkzeuge/bauen.py`.
2. Create the preview image: `python3 werkzeuge/vorschau.py MODEL TEXTURE mods/<name>/vorschau.png`
3. Build everything: `python3 werkzeuge/bauen.py`

When you change a mod, raise the version in `inhalt/manifest.json` first. `bauen.py` tells you if you forgot.

---

Unofficial fan project. Not affiliated with Hypixel Studios. The "Figtree" font is licensed under the SIL Open Font License (`docs/schrift/LICENSE.txt`).
