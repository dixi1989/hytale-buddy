# Hytale Mods

Homemade mods for Hytale 0.8, each with a ready-to-use file to download and its source code.

<!-- MODS -->
| Category | Mod | What it does | Status | Download |
| --- | --- | --- | --- | --- |
| Mechs | [Mechs](mods/mech) | Two mechs you can climb into: one that walks, with four weapons and a jet jump, and one that flies, with lasers, rockets and bombs. | Tested in the game, except going down with a controller and the ways to get in and out added in 2.0.1 and 2.1.0 | [Mech-2.1.0.jar](docs/downloads/Mech-2.1.0.jar) |
| Mechs | [Mech Arena](mods/mecharena) | A world of its own with a big arena: get into the Mech and fight 10 waves of robots. Every wave you clear earns you a badge. | New, not yet tested in the game | [MechArena-1.0.1.jar](docs/downloads/MechArena-1.0.1.jar) |
| Vehicles and flying | [Kids-Vehicles](mods/kids-vehicles) | Six vehicles to drive around the world: a sports car, a rocket car that fires rockets, a tractor, a motorcycle, an e-scooter and a BMX bike that does tricks. | New, not yet tested in the game | [Kids-Vehicles-2.3.0.jar](docs/downloads/Kids-Vehicles-2.3.0.jar) |
| Vehicles and flying | [Jetpack](mods/jetpack) | Wear it on your back, take off and fly wherever you like. No fuel needed, and it works with a controller too. | New, not yet tested in the game | [Jetpack-1.0.2.jar](docs/downloads/Jetpack-1.0.2.jar) |
| Vehicles and flying | [Drone](mods/drone) | Fly a small drone, look around from above and come back to where you started. It works with a controller too. | Starting works in the game, the ways to come back are not yet tested there | [Drone-1.1.0.jar](docs/downloads/Drone-1.1.0.jar) |
| Animals to ride | [Riding Animals](mods/riding-animals) | Ride a sabertooth tiger that runs fast and jumps far, or fly on a dragon that breathes fire. | New, not yet tested in the game | [Riding-Animals-1.3.0.jar](docs/downloads/Riding-Animals-1.3.0.jar) |
| Weapons | [Weapons](mods/laserblaster) | Three powerful weapons that need no ammo: the Laser Blaster, the Rainbow Laser and the Water Cannon, which shoots big waves that sweep enemies away. | Laser Blaster tested in the game, Rainbow Laser and Water Cannon new and not yet tested there | [Laserblaster-2.1.0.zip](docs/downloads/Laserblaster-2.1.0.zip) |
| Friends and helpers | [Bodyguard](mods/bodyguard) | Call a bodyguard with your radio. He follows you everywhere and fights the monsters that attack you, with his fists and with laser sunglasses. | New, not yet tested in the game | [Bodyguard-1.0.0.jar](docs/downloads/Bodyguard-1.0.0.jar) |
| Enemies | [Silly Monsters](mods/silly-monsters) | Fight the giant Poop Monster. It wears a bicycle as glasses and throws small piles of poop at you. | New, not yet tested in the game | [Silly-Monsters-1.0.0.zip](docs/downloads/Silly-Monsters-1.0.0.zip) |
| Worlds and landscapes | [Race Track](mods/rennstrecke) | A world of its own with a race track, high mountains, waterfalls, fields and a big villa with a pool and palm trees. | New, not yet tested in the game | [Rennstrecke-1.1.0.jar](docs/downloads/Rennstrecke-1.1.0.jar) |
| Worlds and landscapes | [Castle Defense](mods/towerdefense) | Tower defense with two worlds: a sunny castle with ten waves and the dark Shadow Castle, a big maze of ruins with fifteen. Place six kinds of units, block the way and combine ice, lightning, fire and poison into stronger powers. | Version 1.0 works in the game. The new parts of 1.1 and 1.2 are not yet tested there | [TowerDefense-1.2.0.jar](docs/downloads/TowerDefense-1.2.0.jar) |
| Worlds and landscapes | [Football Stadium](mods/football) | A world of its own with a big football stadium: dribble past the red team and shoot the ball into their goal. Win a match and take the cup home. | Crash after a goal fixed, not yet confirmed in the game | [Football-1.0.1.jar](docs/downloads/Football-1.0.1.jar) |
| Worlds and landscapes | [Biker Gang](mods/bikergang) | A canyon world where a biker gang guards its camp. Take your Hero Sword, fight past scouts, bikers and bruisers, beat Big Rusty the boss and open his treasure. Ride away on the motorcycles of the bikers you beat. | New, not yet tested in the game | [BikerGang-1.1.0.jar](docs/downloads/BikerGang-1.1.0.jar) |
| Devices for your base | [Mod Spawner](mods/modspawner) | A device for your base that gives you items from all your mods, no Creative Mode needed. | Tested in the game | [ModSpawner-1.2.0.jar](docs/downloads/ModSpawner-1.2.0.jar) |
| Devices for your base | [World Portal](mods/worldportal) | A portal for your base that lists the worlds of all your mods and takes you there with one click, no ticket needed. | New, not yet tested in the game | [World-Portal-1.0.0.jar](docs/downloads/World-Portal-1.0.0.jar) |
<!-- /MODS -->

**The easiest way:** use the [download page](https://dixi1989.github.io/hytale-buddy/). On Steam Deck and Linux PCs, this command shows all mods so you can install, update and remove them:

```bash
curl -fsSL https://raw.githubusercontent.com/dixi1989/hytale-buddy/main/docs/installieren.sh | bash
```

You only need it once. After that, the "Hytale-Mods" launcher is on your desktop and in the start menu. It fetches its latest version every time. To install everything without questions, use `| bash -s -- --alle`. If you like, the launcher is also added to your Steam library, where it works with a controller in Big Picture Mode and Gaming Mode.

**Download a single mod:** click the file in the table, then the "Download raw file" icon on the right. Do not unpack the file.

**Install by hand:** put the file into Hytale's `UserData/Mods` folder and tick the mod in the settings of your world.

## What is where?

Folder and file names are German. The installed mod manager relies on some of them, so please do not rename them.

| Folder | Contents |
| --- | --- |
| `mods/<mod>/inhalt/` | The mod itself, exactly as Hytale reads it |
| `mods/<mod>/mod.json` | Texts and colors for the download page |
| `mods/<mod>/quellen/` | Scripts that generate and check models, textures, sounds and game data |
| `docs/` | The download pages with the finished files. `bauen.py` generates `index.html`, `installation/` and `mods/`; `stil.css` and `seite.js` are edited by hand |
| `docs/installieren.sh` | The mod manager for Steam Deck and Linux PC, reads `docs/downloads/katalog.txt` |
| `docs/grossbild.py` | Its large view for Big Picture Mode, with controller support |
| `docs/steam/` | Artwork for the Steam library entry, drawn by `werkzeuge/steambilder.py` |
| `werkzeuge/` | Tools that build the mod files, preview images and the download pages (templates in `werkzeuge/seite/`) |

The scripts in `quellen/` are working scripts with German comments, mostly with fixed paths (`/home/user/build`). You do not need them to build the finished files or the page.

## Add a new mod

1. Create the folder `mods/<name>/`, put the mod into `inhalt/` and write a `mod.json` modeled on the other mods. All texts in it are English. `"vor_entfernen"` (optional) is a hint the mod manager shows before the mod is removed. `"kategorie"` is `fahrzeuge` (vehicles), `waffen` (weapons), `helfer` (friends and helpers), `gegner` (enemies), `welten` (worlds), `geraete` (devices) or `mechs`. `"gegenstaende"` (optional) lists the items of a mod that has several. Add more categories to `KATEGORIEN` at the top of `werkzeuge/bauen.py`.
2. Create the preview image: `python3 werkzeuge/vorschau.py MODEL TEXTURE mods/<name>/vorschau.png`
3. Build everything: `python3 werkzeuge/bauen.py`

When you change a mod, raise the version in `inhalt/manifest.json` first. `bauen.py` tells you if you forgot.

---

Unofficial fan project. Not affiliated with Hypixel Studios. The "Figtree" font is licensed under the SIL Open Font License (`docs/schrift/LICENSE.txt`).
