# Hytale-Mods

Selbst gemachte Mods für Hytale 0.8, jeweils mit fertiger ZIP-Datei und dem Code dazu.

<!-- MODS -->
| Mod | Was sie macht | Stand | Download |
| --- | --- | --- | --- |
| [Laserblaster](mods/laserblaster) | Eine starke Laserwaffe, die keine Munition braucht. | Im Spiel getestet | [Laserblaster-1.0.0.zip](docs/downloads/Laserblaster-1.0.0.zip) |
| [Sportwagen](mods/sportwagen) | Ein roter Sportwagen, mit dem ihr durch die Welt fahren könnt. | Neu, im Spiel noch nicht getestet | [Sportwagen-1.0.0.zip](docs/downloads/Sportwagen-1.0.0.zip) |
<!-- /MODS -->

**Herunterladen:** In der Tabelle auf die ZIP-Datei klicken, dann rechts auf das Symbol „Download raw file“. Die Datei nicht entpacken.

**Installieren:** ZIP-Datei in den Ordner `UserData/Mods` von Hytale legen und die Mod in den Einstellungen der Welt anhaken.

## Was liegt wo?

| Ordner | Inhalt |
| --- | --- |
| `mods/<mod>/inhalt/` | Der Code der Mod, so wie Hytale ihn liest |
| `mods/<mod>/mod.json` | Texte und Farben für die Übersichtsseite |
| `mods/<mod>/quellen/` | Skripte, die Modelle, Texturen, Klänge und Spieldaten erzeugen und prüfen |
| `docs/` | Die Übersichtsseite mit den fertigen Downloads |
| `werkzeuge/` | Baut ZIP-Dateien, Vorschaubilder und die Übersichtsseite |

Die Skripte in `quellen/` sind Arbeitsskripte mit festen Pfaden (`/home/user/build`). Zum Bauen der ZIP-Dateien und der Seite werden sie nicht gebraucht.

## Neue Mod hinzufügen

1. Ordner `mods/<name>/` anlegen, den Mod-Inhalt nach `inhalt/` legen und eine `mod.json` nach dem Muster der anderen Mods schreiben.
2. Vorschaubild erzeugen: `python3 werkzeuge/vorschau.py MODELL TEXTUR mods/<name>/vorschau.png`
3. Alles bauen: `python3 werkzeuge/bauen.py`

Ändert sich eine Mod, zuerst die Version in `inhalt/manifest.json` erhöhen. `bauen.py` meldet sich, wenn das vergessen wurde.

---

Inoffizielles Fan-Projekt. Es gehört nicht zu Hypixel Studios. Die Schrift „Lilita One“ steht unter der SIL Open Font License (`docs/schrift/LICENSE.txt`).
